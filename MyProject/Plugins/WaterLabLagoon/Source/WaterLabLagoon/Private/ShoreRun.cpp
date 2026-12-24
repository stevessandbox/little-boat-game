#include "ShoreRun.h"

#if !UE_BUILD_SHIPPING
#include "Camera/CameraActor.h"
#include "DynamicRHI.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "LagoonSurface.h"
#include "LivingShore.h"
#include "Misc/FileHelper.h"
#include "UnrealClient.h"

namespace
{
    struct FShoreSea
    {
        const TCHAR* Name;
        float Amplitude, Rotate, Rate;
    };

    const FShoreSea ShoreCases[] = {
        {TEXT("Flat"), 0, 0, 1}, {TEXT("Lagoon"), 1, 0, 1},
        {TEXT("Reduced"), .4f, 0, 1}, {TEXT("Increased"), 1.3f, 0, 1},
        {TEXT("Rotated"), 1, 35, 1}, {TEXT("Fast"), 1, -20, 1.5f}
    };

    const float ShoreTransectY[] = {-6.f, -2.f, 2.f, 6.f, 10.f};
    const TCHAR* ShoreViews[] = {TEXT("Overhead"), TEXT("Low"), TEXT("Gameplay"), TEXT("Shore")};

    void ShoreReport(const TCHAR* Metric, TArray<double>& Times)
    {
        Times.Sort();
        double Sum = 0;
        for (double Time : Times)
        {
            Sum += Time;
        }
        UE_LOG(LogTemp, Display, TEXT("Shore %s N=%d mean=%.3f median=%.3f p95=%.3f ms"),
            Metric, Times.Num(), Sum / Times.Num(), Times[Times.Num() / 2], Times[Times.Num() * 95 / 100]);
        Times.Reset();
    }
}

void FShoreRun::Start(ALivingShore& Shore, const FString& InMode)
{
    Mode = InMode;
    Frame = 0;
    Folder = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()) / TEXT("WaterLab_v05");
    IFileManager::Get().MakeDirectory(*Folder, true);
    ALagoonSurface* Water = Shore.Water;
    if (!IsValid(Water) || (Mode != TEXT("Check") && Mode != TEXT("Film") && Mode != TEXT("Bench") && Mode != TEXT("Cases")))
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
        if (Mode == TEXT("Check") || Mode == TEXT("Cases"))
        {
            Prepare(Shore);
        }
    }
    UE_LOG(LogTemp, Display, TEXT("ShoreRun %s: %s"), *Mode, *Folder);
}

void FShoreRun::Prepare(ALivingShore& Shore)
{
    const FShoreSea& Sea = ShoreCases[Scenario];
    ALagoonSurface& Water = *Shore.Water;
    Water.Profile = Original;
    Water.AmplitudeScale = Sea.Amplitude;
    Water.SimulationSeconds = 0;
    for (FLabWave* Wave : {&Water.Profile.Swell, &Water.Profile.Secondary,
                           &Water.Profile.CrossWave, &Water.Profile.Chop})
    {
        Wave->DirectionDegrees += Sea.Rotate;
        Wave->PeriodSeconds /= Sea.Rate;
    }
    UE_LOG(LogTemp, Display, TEXT("ShoreRun %s amplitude %.2f heading delta %.1f rate %.2f"),
        Sea.Name, Sea.Amplitude, Sea.Rotate, Sea.Rate);
}

void FShoreRun::Record(ALivingShore& Shore, const TCHAR* Case)
{
    ALagoonSurface& Water = *Shore.Water;
    for (float Ym : ShoreTransectY)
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

void FShoreRun::Film(ALivingShore& Shore)
{
    const FString Name(ShoreViews[Scenario]);
    if (Frame == 0)
    {
        ACameraActor* Camera = nullptr;
        for (TActorIterator<ACameraActor> It(Shore.GetWorld()); It; ++It)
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
        Shore.GetWorld()->GetFirstPlayerController()->SetViewTarget(Camera);
    }
    // Extra frames let sky capture settle. Keep every view on the same clock.
    const int32 Warmup = 120;
    if (Frame >= Warmup && Frame < Warmup + 180)
    {
        const FString File = FString::Printf(TEXT("%s_%03d.png"), *Name, Frame - Warmup);
        FScreenshotRequest::RequestScreenshot(Folder / File, false, false);
    }
    Record(Shore, *Name);
    if (++Frame == Warmup + 181)
    {
        Frame = 0;
        if (++Scenario == UE_ARRAY_COUNT(ShoreViews))
        {
            Finish(!bFailed);
            return;
        }
    }
    Shore.Water->SimulationSeconds = Frame / 30.;
}

void FShoreRun::CaptureCases(ALivingShore& Shore)
{
    static const TCHAR* CaseViews[] = {TEXT("Shore"), TEXT("Overhead")};
    const int32 Warmup = 90;
    const int32 LastShot = 90;
    const int32 PerView = Warmup + LastShot + 1;
    const int32 ViewIndex = (Frame / PerView) % UE_ARRAY_COUNT(CaseViews);
    const int32 CaseIndex = Frame / (PerView * UE_ARRAY_COUNT(CaseViews));
    const int32 Local = Frame % PerView;
    if (CaseIndex >= UE_ARRAY_COUNT(ShoreCases))
    {
        Finish(!bFailed);
        return;
    }
    if (CaseIndex != Scenario)
    {
        Scenario = CaseIndex;
        Prepare(Shore);
    }
    const FShoreSea& Sea = ShoreCases[CaseIndex];
    const TCHAR* View = CaseViews[ViewIndex];
    if (Local == 0)
    {
        ACameraActor* Camera = nullptr;
        for (TActorIterator<ACameraActor> It(Shore.GetWorld()); It; ++It)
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
        Shore.GetWorld()->GetFirstPlayerController()->SetViewTarget(Camera);
        UE_LOG(LogTemp, Display, TEXT("ShoreRun Cases %s %s"), Sea.Name, View);
    }
    Shore.Water->SimulationSeconds = FMath::Max(0, Local - Warmup) / 30.;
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
            Record(Shore, Sea.Name);
        }
    }
    ++Frame;
}

void FShoreRun::Step(ALivingShore& Shore)
{
    if (!IsValid(Shore.Water) || Shore.BoundMeshes <= 0)
    {
        Finish(false);
        return;
    }
    if (Mode == TEXT("Film"))
    {
        Film(Shore);
        return;
    }
    if (Mode == TEXT("Cases"))
    {
        CaptureCases(Shore);
        return;
    }
    if (Mode == TEXT("Bench"))
    {
        if (Frame == 0)
        {
            for (TActorIterator<ACameraActor> It(Shore.GetWorld()); It; ++It)
            {
                if (It->ActorHasTag(FName(TEXT("Gameplay"))))
                {
                    Shore.GetWorld()->GetFirstPlayerController()->SetViewTarget(*It);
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
            ShoreReport(TEXT("wall"), Wall);
            ShoreReport(TEXT("gpu"), GPU);
            Finish(!bFailed);
        }
        return;
    }
    const FShoreSea& Sea = ShoreCases[Scenario];
    Record(Shore, Sea.Name);
    ++Frame;
    if (Frame > 240)
    {
        Frame = 0;
        if (++Scenario == UE_ARRAY_COUNT(ShoreCases))
        {
            Finish(!bFailed);
            return;
        }
        Prepare(Shore);
    }
    else
    {
        Shore.Water->SimulationSeconds = Frame / 30.;
    }
}

void FShoreRun::Finish(bool bSuccess)
{
    if (Mode != TEXT("Bench"))
    {
        bSuccess &= FFileHelper::SaveStringToFile(Csv, *(Folder / (Mode + TEXT(".csv"))),
                                                   FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
    }
    UE_LOG(LogTemp, Display, TEXT("ShoreRun %s result %s"), *Mode, bSuccess ? TEXT("PASS") : TEXT("FAIL"));
    FPlatformMisc::RequestExitWithStatus(false, bSuccess ? 0 : 1);
}
#endif
