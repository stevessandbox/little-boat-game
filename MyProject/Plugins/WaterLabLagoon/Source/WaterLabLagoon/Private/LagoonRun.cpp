#include "LagoonRun.h"

#if !UE_BUILD_SHIPPING
#include "LagoonSurface.h"
#include "Camera/CameraActor.h"
#include "Components/SceneCaptureComponent2D.h"
#include "Components/StaticMeshComponent.h"
#include "DynamicRHI.h"
#include "Engine/StaticMesh.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "UnrealClient.h"

namespace
{
    const TCHAR* Names[] = {TEXT("Sinusoidal"), TEXT("Sharpened"), TEXT("Gerstner")};
    const TCHAR* Views[] = {TEXT("Gameplay"), TEXT("Overhead"), TEXT("Low"), TEXT("Crest")};

    void Report(const TCHAR* Shape, const TCHAR* Metric, TArray<double>& Times)
    {
        Times.Sort();
        double Sum = 0;
        for (double Time : Times)
        {
            Sum += Time;
        }
        UE_LOG(LogTemp, Display, TEXT("Lagoon %s %s N=%d mean=%.3f median=%.3f p95=%.3f ms"),
            Shape, Metric, Times.Num(), Sum / Times.Num(), Times[Times.Num()/2], Times[Times.Num()*95/100]);
        Times.Reset();
    }
}

void FLagoonRun::Start(ALagoonSurface& Water, const FString& InMode)
{
    Mode = InMode;
    Water.bUse50cmGrid = FParse::Param(FCommandLine::Get(), TEXT("LabGrid50"));
    Water.bFreeze = Mode != TEXT("Bench");
    Folder = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()) /
        (Water.bUse50cmGrid ? TEXT("WaterLab_v031/50") : TEXT("WaterLab_v031/25"));
    IFileManager::Get().MakeDirectory(*Folder, true);
    Deadline = FPlatformTime::Seconds() + 180;
    UE_LOG(LogTemp, Display, TEXT("Lagoon %s: %s"), *Mode, *Folder);
}

void FLagoonRun::View(ALagoonSurface& Water, FName Tag)
{
    for (TActorIterator<ACameraActor> It(Water.GetWorld()); It; ++It)
    {
        if (It->ActorHasTag(Tag))
        {
            Water.GetWorld()->GetFirstPlayerController()->SetViewTarget(*It);
            return;
        }
    }
    bFailed = true;
    UE_LOG(LogTemp, Error, TEXT("Lagoon missing camera %s"), *Tag.ToString());
}

void FLagoonRun::Step(ALagoonSurface& Water)
{
    if (Frame < 0)
    {
        if (FPlatformTime::Seconds() > Deadline)
        {
            UE_LOG(LogTemp, Error, TEXT("Lagoon missing water depth"));
            FPlatformMisc::RequestExitWithStatus(false, 1);
            return;
        }
        if (--Frame % 60 != 0 || !Depth(Water, true))
        {
            return;
        }
        Frame = 0;
        const FVector Extent = Water.Surface->GetStaticMesh()->GetBounds().BoxExtent;
        UE_LOG(LogTemp, Display, TEXT("Lagoon extents %s"), *Extent.ToString());
        bFailed |= Extent.X < 5055 || Extent.Y < 5055 || Extent.Z < 55;
    }
    const int32 F = Frame++;
    auto Shot = [this](const FString& Name)
    {
        FScreenshotRequest::RequestScreenshot(Folder / (Name + TEXT(".png")), false, false);
    };

    if (Mode == TEXT("Check"))
    {
        // Six held phases, then four cameras, probes and a ripple-free world normal pass.
        const int32 Index = F / 540, Local = F % 540;
        if (Index < 3)
        {
            Water.Shape = static_cast<ELagoonShape>(Index);
            if (Local == 0)
            {
                bFailed |= !QueryChecks(Water);
            }
            if (Local < 180)
            {
                static const double Times[] = {0, .83, 1.97, 3.61, 8.24, 15.32};
                Water.SimulationSeconds = Times[Local / 30];
                if (Local % 30 == 29)
                {
                    bFailed |= !Depth(Water, false);
                }
                return;
            }
            Water.SimulationSeconds = 1.97;
            const int32 Camera = (Local - 180) / 60;
            Water.bShowProbes = Camera == 4;
            if (Local % 60 == 0)
            {
                View(Water, Views[Camera < 4 ? Camera : (Camera == 4 ? 0 : 1)]);
                if (Camera == 5)
                {
                    Water.WaterMID->SetScalarParameterValue(TEXT("RippleStrength"), 0);
                    auto* Player = Water.GetWorld()->GetFirstPlayerController();
                    Player->ConsoleCommand(TEXT("r.BufferVisualizationTarget WorldNormal"));
                    Player->ConsoleCommand(TEXT("ShowFlag.VisualizeBuffer 1"));
                }
            }
            if (Local % 60 == 58)
            {
                Shot(FString(Names[Index]) + TEXT("_") +
                    (Camera < 4 ? Views[Camera] : Camera == 4 ? TEXT("Probes") : TEXT("Normal")));
            }
            if (Local == 539)
            {
                Water.GetWorld()->GetFirstPlayerController()->ConsoleCommand(TEXT("ShowFlag.VisualizeBuffer 2"));
                Water.WaterMID->ClearParameterValues();
            }
            return;
        }
        // Exercise the original fallback and the safety caps separately from the default profile.
        const int32 Extra = F - 1620;
        if (Extra < 60)
        {
            Water.bUseOriginalProfile = Extra < 30;
            Water.Shape = Extra < 30 ? ELagoonShape::Sinusoidal : ELagoonShape::Gerstner;
            Water.AmplitudeScale = Extra < 30 ? 1.f : 4.f;
            Water.HorizontalRatio = 3;
            if (Extra % 30 == 29)
            {
                bFailed |= !Depth(Water, false);
            }
            return;
        }
    }
    else if (Mode == TEXT("Film"))
    {
        const int32 Clip = F / 210, Local = F % 210;
        if (Clip < 6)
        {
            const int32 Index = Clip % 3, Camera = 2 + Clip / 3;
            Water.Shape = static_cast<ELagoonShape>(Index);
            if (Local == 0)
            {
                View(Water, Views[Camera]);
            }
            Water.SimulationSeconds = FMath::Max(0, Local - 60) / 30.;
            if (Local >= 60)
            {
                Shot(FString::Printf(TEXT("%s_%s_%03d"), Names[Index], Views[Camera], Local - 60));
            }
            return;
        }
    }
    else if (Mode == TEXT("Bench"))
    {
        const int32 Index = F / 1200, Local = F % 1200;
        if (Index < 3)
        {
            if (Local == 0)
            {
                Water.Shape = static_cast<ELagoonShape>(Index);
                View(Water, Views[0]);
            }
            const double Now = FPlatformTime::Seconds();
            if (Local >= 300)
            {
                Wall.Add((Now - Previous) * 1000);
                GPU.Add(FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()));
            }
            Previous = Now;
            if (Local == 1199)
            {
                Report(Names[Index], TEXT("wall"), Wall);
                Report(Names[Index], TEXT("GPU"), GPU);
            }
            return;
        }
    }
    else
    {
        bFailed = true;
    }
    UE_LOG(LogTemp, Display, TEXT("Lagoon result %s"), bFailed ? TEXT("FAIL") : TEXT("PASS"));
    FPlatformMisc::RequestExitWithStatus(false, bFailed ? 1 : 0);
}

bool FLagoonRun::QueryChecks(ALagoonSurface& Water)
{
    // Independent central differences at fixed XY, including close to the boundary.
    Water.SimulationSeconds = 1.97;
    Water.Publish();
    FLabSurfaceSample Sample;
    bool Valid = !Water.SampleWaterSurface(FVector(5100, 0, 0), Sample);
    double MaxNormal = 0, MaxSpeed = 0;
    auto Height = [&](FVector P)
    {
        FLabSurfaceSample S;
        Valid &= Water.SampleWaterSurface(P, S);
        return S.HeightCm;
    };
    for (int32 I = -4; I <= 4; ++I)
    {
        const FVector P(I * 1235, I * 731 + 21, 0);
        Valid &= Water.SampleWaterSurface(P, Sample);
        const double X = Height(P + FVector::ForwardVector) - Height(P - FVector::ForwardVector);
        const double Y = Height(P + FVector::RightVector) - Height(P - FVector::RightVector);
        MaxNormal = FMath::Max(MaxNormal, (Sample.Normal - FVector(-X, -Y, 2).GetSafeNormal()).Size());
        Water.SimulationSeconds = 1.969;
        Water.Publish();
        const double Before = Height(P);
        Water.SimulationSeconds = 1.971;
        Water.Publish();
        MaxSpeed = FMath::Max(MaxSpeed, FMath::Abs((Height(P) - Before) / .002 - Sample.VerticalSpeedCmPerSec));
        Water.SimulationSeconds = 1.97;
        Water.Publish();
    }
    UE_LOG(LogTemp, Display, TEXT("Lagoon %s normal delta %.7f speed delta %.5f cm/s"),
        Names[int32(Water.Shape)], MaxNormal, MaxSpeed);
    return Valid && MaxNormal < .001 && MaxSpeed < .05;
}

bool FLagoonRun::Depth(ALagoonSurface& Water, bool bWarmup)
{
    // As in Stage A: unproject actual WPO depth, never trace the undeformed collision mesh.
    constexpr int32 Size = 513;
    const FVector Eye = Water.GetActorLocation() + FVector(0, 0, 5000);
    auto* Capture = NewObject<USceneCaptureComponent2D>(&Water);
    auto* Target = NewObject<UTextureRenderTarget2D>(Capture);
    Target->InitCustomFormat(Size, Size, PF_A32B32G32R32F, true);
    Capture->TextureTarget = Target;
    Capture->CaptureSource = SCS_SceneDepth;
    Capture->PrimitiveRenderMode = ESceneCapturePrimitiveRenderMode::PRM_UseShowOnlyList;
    Capture->ShowOnlyComponent(Water.Surface);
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
    double Peak = 0, Sum = 0;
    const double StartTime = FPlatformTime::Seconds();
    if (Read && Pixels.Num() == Size * Size)
    {
        for (int32 Row = 8; Row <= 504; Row += 8)
        {
            for (int32 Col = 8; Col <= 504; Col += 8)
            {
                const double D = Pixels[Row * Size + Col].R;
                if (!(D > 4900 && D < 5100))
                {
                    continue;
                }
                const FVector P = Eye + FVector((256 - Row) * 2 * D / Size, (Col - 256) * 2 * D / Size, -D);
                FLabSurfaceSample S;
                if (Water.SampleWaterSurface(P, S))
                {
                    const double Error = FMath::Abs(S.HeightCm - P.Z);
                    Peak = FMath::Max(Peak, Error);
                    Sum += Error * Error;
                    ++Count;
                }
            }
        }
    }
    if (!bWarmup)
    {
        UE_LOG(LogTemp, Display, TEXT("Lagoon %s t=%.2f Q=%.3f h=%.2f samples=%d rms=%.4f peak=%.4f cm loop=%.3f ms"),
            Names[int32(Water.Shape)], Water.SimulationSeconds, Water.EffectiveRatio, Water.Harmonic, Count,
            FMath::Sqrt(Sum / FMath::Max(Count, 1)), Peak, (FPlatformTime::Seconds() - StartTime) * 1000);
    }
    return Count == 3969 && (bWarmup || Peak <= 2.);
}
#endif
