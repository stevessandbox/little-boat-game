#include "LabWaveSurface.h"

#include "Components/StaticMeshComponent.h"
#include "DrawDebugHelpers.h"
#include "Engine/StaticMesh.h"
#include "LabRun.h"
#include "Materials/MaterialInstanceDynamic.h"

ALabWaveSurface::ALabWaveSurface()
{
    PrimaryActorTick.bCanEverTick = true;
    PrimaryActorTick.TickGroup = TG_PrePhysics;
    Surface = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("WaveGrid"));
    SetRootComponent(Surface);
    Surface->SetMobility(EComponentMobility::Movable);
    Surface->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Surface->SetGenerateOverlapEvents(false);
    Surface->SetCastShadow(false);
    Surface->SetEvaluateWorldPositionOffsetInRayTracing(true);
}

void ALabWaveSurface::OnConstruction(const FTransform& Transform)
{
    Super::OnConstruction(Transform);
    if (!IsRunningCommandlet())
    {
        Publish();
    }
}

void ALabWaveSurface::BeginPlay()
{
    Super::BeginPlay();
    SimulationSeconds = 0;
#if !UE_BUILD_SHIPPING
    FString Mode;
    if (FParse::Value(FCommandLine::Get(), TEXT("LabRun="), Mode))
    {
        Run = MakeShared<FLabRun>();
        Run->Mode = Mode;
        Run->Start(*this);
    }
#endif
    Publish();
}

void ALabWaveSurface::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    if (!bFreeze)
    {
        SimulationSeconds += DeltaSeconds;
    }
#if !UE_BUILD_SHIPPING
    if (Run)
    {
        Run->Step(*this);
    }
#endif
    Publish();
    if (bShowProbes && WaterMID)
    {
        DrawProbes();
    }
}

void ALabWaveSurface::Publish()
{
    UStaticMesh* Grid = bUse50cmGrid ? CoarseGrid.Get() : FineGrid.Get();
    if (!Grid)
    {
        return;
    }
    if (Surface->GetStaticMesh() != Grid)
    {
        Surface->SetStaticMesh(Grid);
    }
    if (!WaterMID || Surface->GetMaterial(0) != WaterMID)
    {
        WaterMID = Surface->CreateDynamicMaterialInstance(0, Grid->GetMaterial(0));
        if (!WaterMID)
        {
            return;
        }
    }

    const FLabWave* Waves[] = {&Profile.Swell, &Profile.Secondary, &Profile.CrossWave, &Profile.Chop};
    static const FName Slots[] = {TEXT("Swell"), TEXT("Secondary"), TEXT("CrossWave"), TEXT("Chop")};
    float Total = 0;
    for (const FLabWave* Wave : Waves)
    {
        Total += FMath::Max(0.f, Wave->AmplitudeCm);
    }
    // The meshes have +/- 60 cm Z padding; cap the sum, not individual crests.
    const float Scale = FMath::Clamp(AmplitudeScale, 0.f, 55.f / FMath::Max(Total, 0.001f));
    for (int32 I = 0; I < 4; ++I)
    {
        const FLabWave& W = *Waves[I];
        const float K = 2.f * UE_PI / (100.f * FMath::Max(1.f, W.WavelengthM));
        const float D = FMath::DegreesToRadians(W.DirectionDegrees);
        Omega[I] = 2.f * UE_PI / FMath::Max(0.2f, W.PeriodSeconds);
        const double Angle = FMath::DegreesToRadians(double(W.PhaseDegrees)) - Omega[I] * SimulationSeconds;
        Packed[I] = FLinearColor(K * FMath::Cos(D), K * FMath::Sin(D),
            Scale * FMath::Max(0.f, W.AmplitudeCm), float(FMath::Fmod(Angle, 2.0 * UE_DOUBLE_PI)));
        WaterMID->SetVectorParameterValue(Slots[I], Packed[I]);
    }
    WaterMID->SetScalarParameterValue(TEXT("SurfaceSeconds"), float(SimulationSeconds));
}

bool ALabWaveSurface::SampleWaterSurface(FVector WorldLocation, FLabSurfaceSample& Sample) const
{
    Sample = FLabSurfaceSample();
    const FVector P = GetActorTransform().InverseTransformPosition(WorldLocation);
    if (!WaterMID || FMath::Abs(P.X) > 5000 || FMath::Abs(P.Y) > 5000)
    {
        return false;
    }
    FVector N = FVector::UpVector;
    Sample.HeightCm = GetActorLocation().Z;
    for (int32 I = 0; I < 4; ++I)
    {
        const FLinearColor& W = Packed[I];
        float S, C;
        FMath::SinCos(&S, &C, W.R * float(P.X) + W.G * float(P.Y) + W.A);
        Sample.HeightCm += W.B * S;
        N.X -= W.R * W.B * C;
        N.Y -= W.G * W.B * C;
        Sample.VerticalSpeedCmPerSec -= W.B * Omega[I] * C;
    }
    Sample.Normal = GetActorQuat().RotateVector(N.GetSafeNormal());
    return true;
}

void ALabWaveSurface::DrawProbes() const
{
    for (int32 I = -2; I <= 2; ++I)
    {
        for (int32 J = -2; J <= 2; ++J)
        {
            FVector P = GetActorTransform().TransformPosition(FVector(I * 260 + 17, J * 215 + 13, 0));
            FLabSurfaceSample Sample;
            if (SampleWaterSurface(P, Sample))
            {
                P.Z = Sample.HeightCm;
                DrawDebugSphere(GetWorld(), P, 8.f, 12, FColor::Cyan);
                DrawDebugLine(GetWorld(), P, P + Sample.Normal * 65, FColor::Yellow, false, 0, 0, 1.5f);
            }
        }
    }
}
