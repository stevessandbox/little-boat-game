#include "WashRun.h"

#if !UE_BUILD_SHIPPING
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "DynamicRHI.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "LagoonSurface.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "ShallowWash.h"
#include "UnrealClient.h"

namespace
{
    struct FWashSea
    {
        const TCHAR* Name;
        float Amplitude, Rotate, Rate;
    };

    const FWashSea WashCases[] = {
        {TEXT("Flat"), 0, 0, 1}, {TEXT("Lagoon"), 1, 0, 1},
        {TEXT("Reduced"), .4f, 0, 1}, {TEXT("Increased"), 1.3f, 0, 1},
        {TEXT("Rotated"), 1, 35, 1}, {TEXT("Fast"), 1, -20, 1.5f}
    };

    const float WashTransectY[] = {-6.f, -2.f, 2.f, 6.f, 10.f};
    const TCHAR* WashViews[] = {TEXT("Overhead"), TEXT("Low"), TEXT("Gameplay"), TEXT("Shore")};

    void WashReport(const TCHAR* Metric, TArray<double>& Times)
    {
        Times.Sort();
        double Sum = 0;
        for (double Time : Times)
        {
            Sum += Time;
        }
        UE_LOG(LogTemp, Display, TEXT("Wash %s N=%d mean=%.3f median=%.3f p95=%.3f ms"),
            Metric, Times.Num(), Sum / Times.Num(), Times[Times.Num() / 2], Times[Times.Num() * 95 / 100]);
        Times.Reset();
    }
}

void FWashRun::Start(AShallowWash& Wash, const FString& InMode)
{
    Mode = InMode;
    Frame = 0;
    const FString MapPath = Wash.GetWorld() ? Wash.GetWorld()->GetOutermost()->GetName() : FString();
    const bool bLineWash = MapPath.Contains(TEXT("WaterLab_v06ALine"));
    const bool bShoreWash = MapPath.Contains(TEXT("WaterLab_v06AShore"));
    const bool bFrontWashV5 = MapPath.Contains(TEXT("WaterLab_v06AFrontV5"));
    const bool bFrontWash = bFrontWashV5 || MapPath.Contains(TEXT("WaterLab_v06AFront"));
    Folder = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir())
        / (bLineWash ? TEXT("WaterLab_v06ALine")
            : (bShoreWash ? TEXT("WaterLab_v06AShore")
            : (bFrontWashV5 ? TEXT("WaterLab_v06AFrontV5")
            : (bFrontWash ? TEXT("WaterLab_v06AFront") : TEXT("WaterLab_v06A")))));
    FString WashRunDir;
    if (FParse::Value(FCommandLine::Get(), TEXT("WashRunDir="), WashRunDir) && !WashRunDir.IsEmpty())
    {
        Folder = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()) / WashRunDir;
    }
    IFileManager::Get().MakeDirectory(*Folder, true);
    ALagoonSurface* Water = Wash.Water;
    if (!IsValid(Water) || (Mode != TEXT("Check") && Mode != TEXT("Film") && Mode != TEXT("Bench") && Mode != TEXT("Cases") && Mode != TEXT("Retreat")))
    {
        Finish(false);
        return;
    }
    Original = Water->Profile;
    Csv = TEXT("case,frame,time,y,x,waterZ,speed\n");
    if (Mode != TEXT("Bench"))
    {
        Water->bFreeze = true;
        Water->SimulationSeconds = 0;
        if (Mode == TEXT("Retreat") && WashRunDir.IsEmpty())
        {
            Folder = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir())
                / (bLineWash ? TEXT("WaterLab_v06ALine_retreat")
                    : (bShoreWash ? TEXT("WaterLab_v06AShore_retreat")
                    : (bFrontWashV5 ? TEXT("WaterLab_v06AFrontV5_retreat")
                    : (bFrontWash ? TEXT("WaterLab_v06AFront_retreat") : TEXT("WaterLab_v06A_connect")))));
            IFileManager::Get().MakeDirectory(*Folder, true);
        }
        if (Mode == TEXT("Check") || Mode == TEXT("Cases"))
        {
            Prepare(Wash);
        }
    }
    UE_LOG(LogTemp, Display, TEXT("WashRun %s: %s"), *Mode, *Folder);
}

void FWashRun::Prepare(AShallowWash& Wash)
{
    const FWashSea& Sea = WashCases[Scenario];
    ALagoonSurface& Water = *Wash.Water;
    Water.Profile = Original;
    Water.AmplitudeScale = Sea.Amplitude;
    Water.SimulationSeconds = 0;
    for (FLabWave* Wave : {&Water.Profile.Swell, &Water.Profile.Secondary,
                           &Water.Profile.CrossWave, &Water.Profile.Chop})
    {
        Wave->DirectionDegrees += Sea.Rotate;
        Wave->PeriodSeconds /= Sea.Rate;
    }
    UE_LOG(LogTemp, Display, TEXT("WashRun %s amplitude %.2f heading delta %.1f rate %.2f"),
        Sea.Name, Sea.Amplitude, Sea.Rotate, Sea.Rate);
}

void FWashRun::Record(AShallowWash& Wash, const TCHAR* Case)
{
    ALagoonSurface& Water = *Wash.Water;
    for (float Ym : WashTransectY)
    {
        for (int32 IX = 20; IX <= 90; ++IX)
        {
            const float Xm = IX * 0.2f;
            FLabSurfaceSample Sample;
            const bool bHit = Water.SampleWaterSurface(FVector(Xm * 100.f, Ym * 100.f, 0), Sample);
            bFailed |= !bHit || !FMath::IsFinite(Sample.HeightCm);
            Csv += FString::Printf(TEXT("%s,%d,%.6f,%.3f,%.3f,%.5f,%.5f\n"),
                Case, Frame, Water.SimulationSeconds, Ym, Xm, Sample.HeightCm, Sample.VerticalSpeedCmPerSec);
        }
    }
}

void FWashRun::Film(AShallowWash& Wash)
{
    const FString Name(WashViews[Scenario]);
    if (Frame == 0)
    {
        ACameraActor* Camera = nullptr;
        for (TActorIterator<ACameraActor> It(Wash.GetWorld()); It; ++It)
        {
            if (It->ActorHasTag(FName(*Name)))
            {
                Camera = *It;
                break;
            }
        }
        if (!Camera)
        {
            Finish(false);
            return;
        }
        Wash.GetWorld()->GetFirstPlayerController()->SetViewTarget(Camera);
    }
    const int32 Warmup = 120;
    if (Frame >= Warmup && Frame < Warmup + 180)
    {
        const FString File = FString::Printf(TEXT("%s_%03d.png"), *Name, Frame - Warmup);
        FScreenshotRequest::RequestScreenshot(Folder / File, false, false);
    }
    Record(Wash, *Name);
    if (++Frame == Warmup + 181)
    {
        Frame = 0;
        if (++Scenario == UE_ARRAY_COUNT(WashViews))
        {
            Finish(!bFailed);
            return;
        }
    }
    Wash.Water->SimulationSeconds = Frame / 30.;
}

void FWashRun::CaptureCases(AShallowWash& Wash)
{
    static const TCHAR* CaseViews[] = {TEXT("Shore"), TEXT("Overhead"), TEXT("Low")};
    const int32 Warmup = 120;
    const int32 LastShot = 90;
    const int32 PerView = Warmup + LastShot + 1;
    const int32 ViewIndex = (Frame / PerView) % UE_ARRAY_COUNT(CaseViews);
    const int32 CaseIndex = Frame / (PerView * UE_ARRAY_COUNT(CaseViews));
    const int32 Local = Frame % PerView;
    if (CaseIndex >= UE_ARRAY_COUNT(WashCases))
    {
        Finish(!bFailed);
        return;
    }
    if (CaseIndex != Scenario)
    {
        Scenario = CaseIndex;
        Prepare(Wash);
    }
    const FWashSea& Sea = WashCases[CaseIndex];
    const TCHAR* View = CaseViews[ViewIndex];
    if (Local == 0)
    {
        ACameraActor* Camera = nullptr;
        for (TActorIterator<ACameraActor> It(Wash.GetWorld()); It; ++It)
        {
            if (It->ActorHasTag(FName(View)))
            {
                Camera = *It;
                break;
            }
        }
        if (!Camera)
        {
            Finish(false);
            return;
        }
        Wash.GetWorld()->GetFirstPlayerController()->SetViewTarget(Camera);
        UE_LOG(LogTemp, Display, TEXT("WashRun Cases %s %s"), Sea.Name, View);
    }
    Wash.Water->SimulationSeconds = FMath::Max(0, Local - Warmup) / 30.;
    if (Local >= Warmup)
    {
        const int32 Shot = Local - Warmup;
        if (Shot == 0 || Shot == 45 || Shot == 90)
        {
            const FString File = FString::Printf(TEXT("%s_%s_%03d.png"), Sea.Name, View, Shot);
            FScreenshotRequest::RequestScreenshot(Folder / File, false, false);
        }
        if (ViewIndex == 0)
        {
            Record(Wash, Sea.Name);
        }
    }
    ++Frame;
}

void FWashRun::CaptureRetreat(AShallowWash& Wash)
{
    struct FRetreatView
    {
        const TCHAR* Name;
        FVector Location;
        float Fov;
    };
    static const FRetreatView RetreatViews[] = {
        {TEXT("CloseSouth"), FVector(964.f, -3200.f, 1200.f), 50.f},
        {TEXT("CloseNorth"), FVector(1236.f, 3200.f, 1200.f), 50.f},
        {TEXT("CloseSteepNorth"), FVector(876.f, 4000.f, 1200.f), 50.f},
        {TEXT("OverheadSouth"), FVector(964.f, -3200.f, 4300.f), 68.f}
    };
    const int32 TimeCount = 23;
    const int32 Warmup = 120;
    const int32 Settle = 16;
    const int32 Hold = 2;
    const int32 PerTime = (Warmup + Hold) + (UE_ARRAY_COUNT(RetreatViews) - 1) * (Settle + Hold);
    const int32 Tail = 8;
    if (Frame >= TimeCount * PerTime + Tail)
    {
        Finish(!bFailed);
        return;
    }
    if (Frame >= TimeCount * PerTime)
    {
        ++Frame;
        return;
    }
    const int32 TimeIndex = Frame / PerTime;
    const int32 Local = Frame - TimeIndex * PerTime;
    int32 ViewIndex = 0;
    int32 ViewLocal = Local;
    int32 ViewWarmup = Warmup;
    if (Local >= Warmup + Hold)
    {
        const int32 AfterFirst = Local - (Warmup + Hold);
        ViewIndex = 1 + AfterFirst / (Settle + Hold);
        ViewLocal = AfterFirst % (Settle + Hold);
        ViewWarmup = Settle;
    }
    const FRetreatView& View = RetreatViews[ViewIndex];
    const float Time = TimeIndex * 0.25f;
    const bool bHide = FParse::Param(FCommandLine::Get(), TEXT("WashHide"));
    Wash.Water->SimulationSeconds = Time;
    if (ViewLocal == 0)
    {
        FActorSpawnParameters Spawn;
        Spawn.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
        ACameraActor* Camera = Wash.GetWorld()->SpawnActor<ACameraActor>(
            View.Location, FRotator(-90.f, 90.f, 0.f), Spawn);
        if (!Camera)
        {
            Finish(false);
            return;
        }
        Camera->GetCameraComponent()->SetFieldOfView(View.Fov);
        Wash.GetWorld()->GetFirstPlayerController()->SetViewTarget(Camera);
        UE_LOG(LogTemp, Display, TEXT("WashRun Retreat %s t=%.2f %s"),
            View.Name, Time, bHide ? TEXT("hide") : TEXT("wash"));
    }
    if (ViewLocal == ViewWarmup)
    {
        const FString File = FString::Printf(TEXT("%s_t%.2f_%s.png"),
            View.Name, Time, bHide ? TEXT("hide") : TEXT("wash"));
        FScreenshotRequest::RequestScreenshot(Folder / File, false, false);
        UE_LOG(LogTemp, Display, TEXT("WashRun Retreat shot %s"), *File);
    }
    ++Frame;
}

void FWashRun::Step(AShallowWash& Wash)
{
    if (!IsValid(Wash.Water) || Wash.BoundMeshes <= 0)
    {
        Finish(false);
        return;
    }
    if (Mode == TEXT("Retreat"))
    {
        CaptureRetreat(Wash);
        return;
    }
    if (Mode == TEXT("Film"))
    {
        Film(Wash);
        return;
    }
    if (Mode == TEXT("Cases"))
    {
        CaptureCases(Wash);
        return;
    }
    if (Mode == TEXT("Bench"))
    {
        if (Frame == 0)
        {
            for (TActorIterator<ACameraActor> It(Wash.GetWorld()); It; ++It)
            {
                if (It->ActorHasTag(FName(TEXT("Gameplay"))))
                {
                    Wash.GetWorld()->GetFirstPlayerController()->SetViewTarget(*It);
                    break;
                }
            }
        }
        const double Now = FPlatformTime::Seconds();
        if (Frame >= 300)
        {
            Wall.Add((Now - Previous) * 1000.);
            GPU.Add(FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()));
        }
        Previous = Now;
        if (++Frame == 1200)
        {
            WashReport(TEXT("wall"), Wall);
            WashReport(TEXT("gpu"), GPU);
            UE_LOG(LogTemp, Display, TEXT("Wash ConnectUpdateMs %.3f"), Wash.ConnectUpdateMs);
            Finish(!bFailed);
        }
        return;
    }
    const FWashSea& Sea = WashCases[Scenario];
    Record(Wash, Sea.Name);
    ++Frame;
    if (Frame > 240)
    {
        Frame = 0;
        if (++Scenario == UE_ARRAY_COUNT(WashCases))
        {
            Finish(!bFailed);
            return;
        }
        Prepare(Wash);
    }
    else
    {
        Wash.Water->SimulationSeconds = Frame / 30.;
    }
}

void FWashRun::Finish(bool bSuccess)
{
    if (Mode != TEXT("Bench"))
    {
        bSuccess &= FFileHelper::SaveStringToFile(Csv, *(Folder / (Mode + TEXT(".csv"))),
                                                   FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
    }
    UE_LOG(LogTemp, Display, TEXT("WashRun %s result %s"), *Mode, bSuccess ? TEXT("PASS") : TEXT("FAIL"));
    FPlatformMisc::RequestExitWithStatus(false, bSuccess ? 0 : 1);
}
#endif
