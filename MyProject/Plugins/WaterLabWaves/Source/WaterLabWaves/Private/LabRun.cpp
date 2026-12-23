#include "LabRun.h"

#if !UE_BUILD_SHIPPING
#include "Camera/CameraActor.h"
#include "Components/SceneCaptureComponent2D.h"
#include "Components/StaticMeshComponent.h"
#include "DynamicRHI.h"
#include "Engine/GameViewportClient.h"
#include "Engine/StaticMesh.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "LabWaveSurface.h"
#include "UnrealClient.h"

namespace
{
    void View(ALabWaveSurface& Actor, FName Tag)
    {
        for (TActorIterator<ACameraActor> It(Actor.GetWorld()); It; ++It)
        {
            if (It->ActorHasTag(Tag))
            {
                Actor.GetWorld()->GetFirstPlayerController()->SetViewTarget(*It);
                return;
            }
        }
        UE_LOG(LogTemp, Error, TEXT("WaterLab missing camera %s"), *Tag.ToString());
    }

    void Summarize(const TCHAR* Name, TArray<double>& Times)
    {
        Times.Sort();
        double Total = 0;
        for (double T : Times)
        {
            Total += T;
        }
        UE_LOG(LogTemp, Display, TEXT("WaterLab %s N=%d mean=%.3f median=%.3f p95=%.3f ms"),
            Name, Times.Num(), Total / Times.Num(), Times[Times.Num()/2], Times[Times.Num()*95/100]);
    }
}

void FLabRun::Start(ALabWaveSurface& Actor)
{
    Actor.bUse50cmGrid = FParse::Param(FCommandLine::Get(), TEXT("LabGrid50"));
    Actor.bFreeze = Mode != TEXT("Bench");
    Folder = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()) /
        (Actor.bUse50cmGrid ? TEXT("WaterLab_v03/50") : TEXT("WaterLab_v03/25"));
    IFileManager::Get().MakeDirectory(*Folder, true);
    LoadDeadline = FPlatformTime::Seconds() + 120.0;
    UE_LOG(LogTemp, Display, TEXT("WaterLab %s: %s"), *Mode, *Folder);
}

void FLabRun::Step(ALabWaveSurface& Actor)
{
    // On a cold DDC the scene can render without the water pass for seconds.
    // Only begin the timed run once the actual water geometry is visible.
    if (Frame < 0)
    {
        if (FPlatformTime::Seconds() > LoadDeadline)
        {
            UE_LOG(LogTemp, Error, TEXT("WaterLab never received valid water depth"));
            FPlatformMisc::RequestExitWithStatus(false, 1);
            return;
        }
        if (--Frame % 60 != 0 || !CheckDepth(Actor, true))
        {
            return;
        }
        Frame = 0;
        const FIntPoint Size = Actor.GetWorld()->GetGameViewport()->Viewport->GetSizeXY();
        const float Extent = Actor.Surface->GetStaticMesh()->GetBounds().BoxExtent.Z;
        UE_LOG(LogTemp, Display, TEXT("WaterLab ready %dx%d %s zBounds=+/-%.1f cm"),
            Size.X, Size.Y, *Actor.Surface->GetStaticMesh()->GetName(), Extent);
        bFailed |= Extent < 55.f;
    }
    const int32 F = Frame++;
    const bool Film = Mode == TEXT("Film");
    const bool Bench = Mode == TEXT("Bench");
    const TCHAR* Views[] = {TEXT("Gameplay"), TEXT("Low"), TEXT("Overhead")};
    auto Shot = [this](const FString& Name)
    {
        FScreenshotRequest::RequestScreenshot(Folder / (Name + TEXT(".png")), false, false);
    };

    if (Bench)
    {
        if (F == 0)
        {
            View(Actor, Views[0]);
        }
        const double Now = FPlatformTime::Seconds();
        if (F >= 300)
        {
            FrameMs.Add((Now - LastFrame) * 1000);
            GpuMs.Add(FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()));
        }
        LastFrame = Now;
        if (FrameMs.Num() < 900)
        {
            return;
        }
        Summarize(TEXT("Wall"), FrameMs);
        Summarize(TEXT("GPU"), GpuMs);
    }
    else if (Film)
    {
        // Advance the material and CPU clock by exactly 1/30 s per saved frame.
        const int32 Clip = F / 210;
        const int32 Local = F % 210;
        if (Clip < 2)
        {
            if (Local == 0)
            {
                View(Actor, Views[Clip]);
            }
            Actor.SimulationSeconds = FMath::Max(0, Local - 60) / 30.0;
            if (Local >= 60)
            {
                Shot(FString::Printf(TEXT("%s_%03d"), Views[Clip], Local - 60));
            }
            return;
        }
    }
    else if (Mode == TEXT("Check"))
    {
        // Hold each phase through several rendered frames before reading depth.
        static const double Times[] = {0, 0.83, 1.97, 3.61, 8.24, 15.32};
        if (F < 180)
        {
            Actor.SimulationSeconds = Times[F / 30];
            if (F % 30 == 29)
            {
                bFailed |= !CheckDepth(Actor);
            }
            return;
        }
        const int32 Index = (F - 180) / 60;
        if (Index < 4)
        {
            Actor.SimulationSeconds = 1.97;
            Actor.bShowProbes = Index == 3;
            if (F % 60 == 0)
            {
                View(Actor, Views[Index % 3]);
            }
            if (F % 60 == 58)
            {
                Shot(Index == 3 ? TEXT("Probes") : Views[Index]);
            }
            return;
        }
    }
    else
    {
        UE_LOG(LogTemp, Error, TEXT("Unknown WaterLab run mode"));
        bFailed = true;
    }
    UE_LOG(LogTemp, Display, TEXT("WaterLab result %s"), bFailed ? TEXT("FAIL") : TEXT("PASS"));
    FPlatformMisc::RequestExitWithStatus(false, bFailed ? 1 : 0);
}

bool FLabRun::CheckDepth(ALabWaveSurface& Actor, bool bWarmup)
{
    // Read the actual rasterized WPO triangles. No collision traces, substituted
    // material or second CPU evaluation of the mesh. A square 90-degree lens
    // makes the pixel-centre ray's transverse offset exactly NDC * linear depth.
    constexpr int32 Size = 513;
    const FVector Eye = Actor.GetActorLocation() + FVector(0, 0, 5000);
    USceneCaptureComponent2D* Capture = NewObject<USceneCaptureComponent2D>(&Actor);
    UTextureRenderTarget2D* Target = NewObject<UTextureRenderTarget2D>(Capture);
    Target->InitCustomFormat(Size, Size, PF_A32B32G32R32F, true);
    Capture->TextureTarget = Target;
    Capture->CaptureSource = SCS_SceneDepth;
    Capture->PrimitiveRenderMode = ESceneCapturePrimitiveRenderMode::PRM_UseShowOnlyList;
    Capture->ShowOnlyComponent(Actor.Surface);
    Capture->ShowFlags.SetTemporalAA(false);
    Capture->ShowFlags.SetAntiAliasing(false);
    Capture->FOVAngle = 90;
    Capture->bCaptureEveryFrame = false;
    Capture->bCaptureOnMovement = false;
    Capture->SetWorldLocationAndRotation(Eye, FRotator(-90, 0, 0));
    Capture->RegisterComponent();
    Capture->CaptureScene();
    TArray<FLinearColor> Pixels;
    const bool Read = Target->GameThread_GetRenderTargetResource()->ReadLinearColorPixels(Pixels);
    Capture->DestroyComponent();

    int32 Count = 0;
    double Peak = 0, SumSquares = 0;
    FVector Worst = FVector::ZeroVector;
    if (Read && Pixels.Num() == Size * Size)
    {
        for (int32 Row = 8; Row <= 504; Row += 8)
        {
            for (int32 Col = 8; Col <= 504; Col += 8)
            {
                const double Depth = Pixels[Row * Size + Col].R;
                if (!(Depth > 4900 && Depth < 5100))
                {
                    continue;
                }
                const double PixelCm = 2 * Depth / Size;
                const FVector P = Eye + FVector((256 - Row) * PixelCm, (Col - 256) * PixelCm, -Depth);
                FLabSurfaceSample Sample;
                if (Actor.SampleWaterSurface(P, Sample))
                {
                    const double Error = FMath::Abs(Sample.HeightCm - P.Z);
                    if (Error > Peak)
                    {
                        Peak = Error;
                        Worst = P;
                    }
                    SumSquares += Error * Error;
                    ++Count;
                }
            }
        }
    }
    if (bWarmup)
    {
        return Count == 3969;
    }
    UE_LOG(LogTemp, Display, TEXT("WaterLab depth t=%.2f samples=%d rms=%.4f peak=%.4f cm at %s centerDepth=%.4f"),
        Actor.SimulationSeconds, Count, FMath::Sqrt(SumSquares / FMath::Max(Count, 1)), Peak,
        *Worst.ToString(), Pixels.Num() ? Pixels[Pixels.Num() / 2].R : -1.f);
    return Count == 3969 && Peak <= 2.0;
}
#endif
