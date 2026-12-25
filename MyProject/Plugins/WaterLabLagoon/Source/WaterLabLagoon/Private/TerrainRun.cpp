#include "TerrainRun.h"

#if !UE_BUILD_SHIPPING
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "DynamicRHI.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "LagoonSurface.h"
#include "LivingShore.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/Parse.h"
#include "UnrealClient.h"

void FTerrainRun::Start(ALivingShore& Shore, const FString& InMode)
{
    Mode = InMode;
    Frame = 0;
    bHide = FParse::Param(FCommandLine::Get(), TEXT("TerrainHide"));
    Folder = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir())
        / (bHide ? TEXT("WaterLab_v07Terrain_hide") : TEXT("WaterLab_v07Terrain_game"));
    FString TerrainRunDir;
    if (FParse::Value(FCommandLine::Get(), TEXT("TerrainRunDir="), TerrainRunDir) && !TerrainRunDir.IsEmpty())
    {
        Folder = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()) / TerrainRunDir;
    }
    IFileManager::Get().MakeDirectory(*Folder, true);
    if (!IsValid(Shore.Water) || (Mode != TEXT("Capture") && Mode != TEXT("Bench")))
    {
        Finish(false);
        return;
    }
    Shore.Water->bFreeze = Mode != TEXT("Bench");
    if (Mode != TEXT("Bench"))
    {
        Shore.Water->SimulationSeconds = 0;
    }
    ApplyHide(Shore);
    UE_LOG(LogTemp, Display, TEXT("TerrainRun %s: %s"), *Mode, *Folder);
}

void FTerrainRun::ApplyHide(ALivingShore& Shore)
{
    const float Amount = bHide ? 0.f : 1.f;
    for (UMaterialInstanceDynamic* MID : Shore.ShoreMIDs)
    {
        if (MID)
        {
            MID->SetScalarParameterValue(TEXT("ContactAmount"), Amount);
        }
    }
}

void FTerrainRun::Capture(ALivingShore& Shore)
{
    static const TCHAR* TerrainViews[] = {
        TEXT("Overhead"), TEXT("Gameplay"),
        TEXT("BeachClose"), TEXT("BeachOverhead"),
        TEXT("SteepClose"), TEXT("SteepOverhead"),
        TEXT("RockClose"),
        TEXT("InletClose"), TEXT("InletOverhead"),
        TEXT("LakeClose"), TEXT("LakeOverhead")
    };
    const int32 TimeCount = 6;
    const int32 Warmup = 90;
    const int32 Settle = 18;
    const int32 Hold = 2;
    const int32 PerTime = (Warmup + Hold) + (UE_ARRAY_COUNT(TerrainViews) - 1) * (Settle + Hold);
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
    const float Time = TimeIndex * 0.50f;
    Shore.Water->SimulationSeconds = Time;
    ApplyHide(Shore);
    if (ViewLocal == 0)
    {
        ACameraActor* Camera = nullptr;
        for (TActorIterator<ACameraActor> It(Shore.GetWorld()); It; ++It)
        {
            if (It->ActorHasTag(FName(TerrainViews[ViewIndex])) || It->GetActorLabel() == TerrainViews[ViewIndex])
            {
                Camera = *It;
                break;
            }
        }
        if (!Camera)
        {
            bFailed = true;
            Finish(false);
            return;
        }
        Shore.GetWorld()->GetFirstPlayerController()->SetViewTarget(Camera);
        UE_LOG(LogTemp, Display, TEXT("TerrainRun Capture %s t=%.2f %s"),
            TerrainViews[ViewIndex], Time, bHide ? TEXT("hide") : TEXT("contact"));
    }
    if (ViewLocal == ViewWarmup)
    {
        const FString File = FString::Printf(TEXT("%s_t%.2f_%s.png"),
            TerrainViews[ViewIndex], Time, bHide ? TEXT("hide") : TEXT("contact"));
        FScreenshotRequest::RequestScreenshot(Folder / File, false, false);
        UE_LOG(LogTemp, Display, TEXT("TerrainRun shot %s"), *File);
    }
    ++Frame;
}

void FTerrainRun::Bench(ALivingShore& Shore)
{
    if (Frame == 0)
    {
        for (TActorIterator<ACameraActor> It(Shore.GetWorld()); It; ++It)
        {
            if (It->ActorHasTag(FName(TEXT("Gameplay"))) || It->GetActorLabel() == TEXT("Gameplay"))
            {
                Shore.GetWorld()->GetFirstPlayerController()->SetViewTarget(*It);
                break;
            }
        }
        ApplyHide(Shore);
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
        auto Report = [](const TCHAR* Metric, TArray<double>& Times)
        {
            Times.Sort();
            double Sum = 0;
            for (double Time : Times)
            {
                Sum += Time;
            }
            UE_LOG(LogTemp, Display, TEXT("Terrain %s N=%d mean=%.3f median=%.3f p95=%.3f ms"),
                Metric, Times.Num(), Sum / Times.Num(), Times[Times.Num() / 2], Times[Times.Num() * 95 / 100]);
        };
        Report(TEXT("wall"), Wall);
        Report(TEXT("gpu"), GPU);
        Finish(!bFailed);
    }
}

void FTerrainRun::Step(ALivingShore& Shore)
{
    if (!IsValid(Shore.Water) || Shore.BoundMeshes <= 0)
    {
        Finish(false);
        return;
    }
    if (Mode == TEXT("Bench"))
    {
        Bench(Shore);
        return;
    }
    Capture(Shore);
}

void FTerrainRun::Finish(bool bSuccess)
{
    UE_LOG(LogTemp, Display, TEXT("TerrainRun %s result %s"), *Mode, bSuccess ? TEXT("PASS") : TEXT("FAIL"));
    FPlatformMisc::RequestExitWithStatus(false, bSuccess ? 0 : 1);
}
#endif
