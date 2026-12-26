#include "HybridWaterProbe.h"

#include "BuoyancyComponent.h"
#include "BuoyancyTypes.h"
#include "Camera/CameraActor.h"
#include "DrawDebugHelpers.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "HybridBuoyantActor.h"
#include "HybridWaterProxy.h"
#include "Kismet/GameplayStatics.h"
#include "LagoonSurface.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"

AHybridWaterProbe::AHybridWaterProbe()
{
    PrimaryActorTick.bCanEverTick = true;
    PrimaryActorTick.TickGroup = TG_PostPhysics;
    CaptureTimes = { 2.0f, 4.5f, 7.0f, 10.0f, 13.0f, 16.0f, 18.5f };
    CaptureCameras = {
        TEXT("Gameplay"),
        TEXT("CrateClose"),
        TEXT("BoatClose"),
        TEXT("ShoreFloat"),
        TEXT("InletClose"),
        TEXT("DebugHeights"),
        TEXT("Low")
    };
}

void AHybridWaterProbe::BeginPlay()
{
    Super::BeginPlay();
    ResolveActors();
    const FString Dir = FPaths::ProjectSavedDir() / TEXT("WaterLab_v085HybridWater") / TEXT("play");
    IFileManager::Get().MakeDirectory(*Dir, true);
    CsvPath = Dir / TEXT("hybrid_probe.csv");
    FActorSpawnParameters Params;
    Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
    FollowCamera = GetWorld()->SpawnActor<ACameraActor>(FVector::ZeroVector, FRotator::ZeroRotator, Params);
    FFileHelper::SaveStringToFile(
        TEXT("time,label,x,y,custom_z,native_z,delta_cm,native_ok,custom_ok,pontoon_z,pontoon_water_z,actor_z\n"),
        *CsvPath);
}

void AHybridWaterProbe::ResolveActors()
{
    UWorld* World = GetWorld();
    if (!World)
    {
        return;
    }
    if (!IsValid(Lagoon))
    {
        for (TActorIterator<ALagoonSurface> It(World); It; ++It)
        {
            Lagoon = *It;
            break;
        }
    }
    if (!IsValid(Proxy))
    {
        for (TActorIterator<AHybridWaterProxy> It(World); It; ++It)
        {
            Proxy = *It;
            break;
        }
    }
    if (IsValid(Lagoon))
    {
        AddTickPrerequisiteActor(Lagoon);
    }
    if (IsValid(Proxy))
    {
        AddTickPrerequisiteActor(Proxy);
        Proxy->ConfigureProxy();
    }
}

void AHybridWaterProbe::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    Elapsed += DeltaSeconds;
    SampleAndLog();
    CaptureIfNeeded();
}

void AHybridWaterProbe::SampleAndLog()
{
    if (!IsValid(Lagoon) || !IsValid(Proxy))
    {
        ResolveActors();
        if (!IsValid(Lagoon) || !IsValid(Proxy))
        {
            return;
        }
    }

    struct FProbePoint
    {
        const TCHAR* Label;
        FVector Location;
    };
    const FProbePoint Points[] = {
        { TEXT("calm"), FVector(-1800.f, -800.f, 0.f) },
        { TEXT("offshore"), FVector(-2800.f, -400.f, 0.f) },
        { TEXT("inlet"), FVector(-2050.f, 15.f, 0.f) },
        { TEXT("lagoon"), FVector(720.f, 40.f, 0.f) },
        { TEXT("shore"), FVector(-1350.f, -2800.f, 0.f) },
        { TEXT("crate"), FVector(-2200.f, -1200.f, 0.f) },
        { TEXT("boat"), FVector(-2800.f, -1000.f, 0.f) }
    };

    FString Rows;
    for (const FProbePoint& Point : Points)
    {
        FLabSurfaceSample Sample;
        const bool bCustom = Lagoon->SampleWaterSurface(Point.Location, Sample);
        FVector NativeSurface, NativeNormal;
        float NativeDepth = 0.f;
        const bool bNative = Proxy->QueryNativeSurface(Point.Location, NativeSurface, NativeNormal, NativeDepth);
        QueryCount += 2;
        const float CustomZ = bCustom ? float(Sample.HeightCm) : 0.f;
        const float NativeZ = bNative ? NativeSurface.Z : 0.f;
        const float Delta = (bCustom && bNative) ? (NativeZ - CustomZ) : 0.f;

        if (bShowDebug)
        {
            if (bCustom)
            {
                DrawDebugSphere(GetWorld(), FVector(Point.Location.X, Point.Location.Y, CustomZ), 10.f, 8, FColor::Cyan, false, 0.f, 0, 1.5f);
            }
            if (bNative)
            {
                DrawDebugSphere(GetWorld(), NativeSurface + FVector(0.f, 0.f, 8.f), 8.f, 8, FColor::Magenta, false, 0.f, 0, 1.5f);
                DrawDebugLine(GetWorld(),
                    FVector(Point.Location.X, Point.Location.Y, CustomZ),
                    NativeSurface,
                    FMath::Abs(Delta) < 2.f ? FColor::Green : FColor::Red,
                    false, 0.f, 0, 1.2f);
            }
        }

        Rows += FString::Printf(TEXT("%.3f,%s,%.1f,%.1f,%.3f,%.3f,%.3f,%d,%d,,,\n"),
            Elapsed, Point.Label, Point.Location.X, Point.Location.Y,
            CustomZ, NativeZ, Delta, bNative ? 1 : 0, bCustom ? 1 : 0);
    }

    for (TActorIterator<AHybridBuoyantActor> It(GetWorld()); It; ++It)
    {
        AHybridBuoyantActor* Body = *It;
        if (!IsValid(Body) || !Body->Buoyancy)
        {
            continue;
        }
        const FVector ActorLoc = Body->GetActorLocation();
        FLabSurfaceSample Sample;
        const bool bCustom = Lagoon->SampleWaterSurface(ActorLoc, Sample);
        FVector NativeSurface, NativeNormal;
        float NativeDepth = 0.f;
        const bool bNative = Proxy->QueryNativeSurface(ActorLoc, NativeSurface, NativeNormal, NativeDepth);
        QueryCount += 2;
        const float CustomZ = bCustom ? float(Sample.HeightCm) : 0.f;
        const float NativeZ = bNative ? NativeSurface.Z : 0.f;
        float PontoonWater = 0.f;
        int32 PontoonCount = 0;
        for (const FSphericalPontoon& Pontoon : Body->Buoyancy->BuoyancyData.Pontoons)
        {
            PontoonWater += Pontoon.WaterHeight;
            ++PontoonCount;
            if (bShowDebug)
            {
                DrawDebugSphere(GetWorld(), Pontoon.CenterLocation, 6.f, 6,
                    Pontoon.bIsInWater ? FColor::Yellow : FColor::Silver, false, 0.f, 0, 1.f);
            }
        }
        if (PontoonCount > 0)
        {
            PontoonWater /= float(PontoonCount);
        }
        const TCHAR* Label = Body->Kind == EHybridFloatKind::Boat ? TEXT("boat_actor") : TEXT("crate_actor");
        const int32 Sim = (Body->Hull && Body->Hull->IsSimulatingPhysics()) ? 1 : 0;
        const int32 Overlap = Body->Buoyancy->IsOverlappingWaterBody() ? 1 : 0;
        float Coeff = 0.f, ForceZ = 0.f, Immersion = 0.f;
        int32 InWater = 0;
        if (Body->Buoyancy->BuoyancyData.Pontoons.Num() > 0)
        {
            const FSphericalPontoon& P0 = Body->Buoyancy->BuoyancyData.Pontoons[0];
            Coeff = P0.PontoonCoefficient;
            ForceZ = P0.LocalForce.Z;
            Immersion = P0.ImmersionDepth;
            InWater = P0.bIsInWater ? 1 : 0;
        }
        Rows += FString::Printf(TEXT("%.3f,%s,%.1f,%.1f,%.3f,%.3f,%.3f,%d,%d,%.3f,%.3f,%.3f,sim=%d,overlap=%d,pontoons=%d,coeff=%.3f,force=%.1f,imm=%.2f,in=%d\n"),
            Elapsed, Label, ActorLoc.X, ActorLoc.Y, CustomZ, NativeZ,
            (bCustom && bNative) ? (NativeZ - CustomZ) : 0.f,
            bNative ? 1 : 0, bCustom ? 1 : 0,
            ActorLoc.Z, PontoonWater, ActorLoc.Z,
            Sim, Overlap, Body->Buoyancy->BuoyancyData.Pontoons.Num(),
            Coeff, ForceZ, Immersion, InWater);

        if (Body->Kind == EHybridFloatKind::Boat)
        {
            int32 PontoonIndex = 0;
            for (const FSphericalPontoon& Pontoon : Body->Buoyancy->BuoyancyData.Pontoons)
            {
                FLabSurfaceSample PontoonSample;
                const bool bPontoonCustom = Lagoon->SampleWaterSurface(Pontoon.CenterLocation, PontoonSample);
                const float PontoonCustomZ = bPontoonCustom ? float(PontoonSample.HeightCm) : 0.f;
                Rows += FString::Printf(
                    TEXT("%.3f,boat_pontoon_%d,%.1f,%.1f,%.3f,%.3f,%.3f,%d,%d,%.3f,%.3f,%.3f\n"),
                    Elapsed, PontoonIndex, Pontoon.CenterLocation.X, Pontoon.CenterLocation.Y,
                    PontoonCustomZ, Pontoon.WaterHeight, Pontoon.WaterHeight - PontoonCustomZ,
                    Pontoon.bIsInWater ? 1 : 0, bPontoonCustom ? 1 : 0,
                    Pontoon.CenterLocation.Z, Pontoon.WaterHeight, ActorLoc.Z);
                ++PontoonIndex;
            }
        }

        if (bShowDebug && bCustom)
        {
            DrawDebugSphere(GetWorld(), FVector(ActorLoc.X, ActorLoc.Y, CustomZ), 14.f, 10, FColor::Cyan, false, 0.f, 0, 2.f);
        }
    }

    FFileHelper::SaveStringToFile(Rows, *CsvPath, FFileHelper::EEncodingOptions::AutoDetect, &IFileManager::Get(), FILEWRITE_Append);
}

void AHybridWaterProbe::SwitchCamera(const TCHAR* Tag)
{
    UWorld* World = GetWorld();
    if (!World)
    {
        return;
    }
    APlayerController* PC = UGameplayStatics::GetPlayerController(World, 0);
    if (!PC)
    {
        return;
    }
    for (TActorIterator<ACameraActor> It(World); It; ++It)
    {
        if (It->ActorHasTag(Tag))
        {
            PC->SetViewTarget(*It);
            return;
        }
    }
}

void AHybridWaterProbe::FrameSubject(const FVector& Target, float DistanceCm, float HeightCm)
{
    UWorld* World = GetWorld();
    if (!World || !IsValid(FollowCamera))
    {
        return;
    }
    const FVector CameraLoc = Target + FVector(-DistanceCm * 0.38f, -DistanceCm * 0.28f, HeightCm);
    FollowCamera->SetActorLocation(CameraLoc);
    FollowCamera->SetActorRotation((Target - CameraLoc).Rotation());
    if (APlayerController* PC = UGameplayStatics::GetPlayerController(World, 0))
    {
        PC->SetViewTarget(FollowCamera);
    }
}

AHybridBuoyantActor* AHybridWaterProbe::FindBody(EHybridFloatKind Kind, const FVector& Near) const
{
    AHybridBuoyantActor* Best = nullptr;
    float BestDistSq = TNumericLimits<float>::Max();
    for (TActorIterator<AHybridBuoyantActor> It(GetWorld()); It; ++It)
    {
        if (It->Kind != Kind)
        {
            continue;
        }
        const float DistSq = FVector::DistSquared(It->GetActorLocation(), Near);
        if (DistSq < BestDistSq)
        {
            BestDistSq = DistSq;
            Best = *It;
        }
    }
    return Best;
}

void AHybridWaterProbe::WriteSummary() const
{
    const FString Dir = FPaths::ProjectSavedDir() / TEXT("WaterLab_v085HybridWater") / TEXT("play");
    const FString Path = Dir / TEXT("hybrid_probe_summary.txt");
    FFileHelper::SaveStringToFile(
        FString::Printf(TEXT("elapsed=%.3f query_count=%d captures=%d\n"), Elapsed, QueryCount, CaptureIndex),
        *Path);
}

void AHybridWaterProbe::CaptureIfNeeded()
{
    if (bCapturePending)
    {
        if (CaptureWaitFrames > 0)
        {
            --CaptureWaitFrames;
            return;
        }
        const FString Dir = FPaths::ProjectSavedDir() / TEXT("WaterLab_v085HybridWater") / TEXT("play");
        const FString Path = Dir / FString::Printf(TEXT("play_%02d_t%.1f.png"), CaptureIndex, CaptureTimes[CaptureIndex]);
        FScreenshotRequest::RequestScreenshot(Path, false, false);
        bCapturePending = false;
        ++CaptureIndex;
        WriteSummary();
        return;
    }
    if (CaptureIndex >= CaptureTimes.Num() || Elapsed < CaptureTimes[CaptureIndex])
    {
        if (Elapsed >= 19.5f)
        {
            WriteSummary();
        }
        return;
    }
    const FString Camera = CaptureCameras.IsValidIndex(CaptureIndex) ? CaptureCameras[CaptureIndex] : TEXT("Gameplay");
    if (Camera == TEXT("CrateClose"))
    {
        if (AHybridBuoyantActor* Body = FindBody(EHybridFloatKind::Crate, FVector(-2200.f, -1200.f, 0.f)))
        {
            FrameSubject(Body->GetActorLocation() + FVector(0.f, 0.f, 10.f), 380.f, 320.f);
        }
        else
        {
            FrameSubject(FVector(-2200.f, -1200.f, 20.f), 380.f, 320.f);
        }
    }
    else if (Camera == TEXT("BoatClose"))
    {
        if (AHybridBuoyantActor* Body = FindBody(EHybridFloatKind::Boat, FVector(-3600.f, -400.f, 0.f)))
        {
            FrameSubject(Body->GetActorLocation() + FVector(0.f, 0.f, 20.f), 980.f, 420.f);
        }
    }
    else if (Camera == TEXT("ShoreFloat"))
    {
        if (AHybridBuoyantActor* Body = FindBody(EHybridFloatKind::Crate, FVector(-1320.f, -2640.f, 0.f)))
        {
            FrameSubject(Body->GetActorLocation() + FVector(0.f, 0.f, 10.f), 400.f, 320.f);
        }
    }
    else if (Camera == TEXT("InletClose"))
    {
        if (AHybridBuoyantActor* Body = FindBody(EHybridFloatKind::Crate, FVector(-2050.f, 20.f, 0.f)))
        {
            FrameSubject(Body->GetActorLocation() + FVector(0.f, 0.f, 10.f), 440.f, 320.f);
        }
    }
    else
    {
        SwitchCamera(*Camera);
    }
    bCapturePending = true;
    CaptureWaitFrames = 2;
}
