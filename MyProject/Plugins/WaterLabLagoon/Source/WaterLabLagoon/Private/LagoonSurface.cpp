#include "LagoonSurface.h"
#include "LagoonRun.h"
#include "Components/StaticMeshComponent.h"
#include "DrawDebugHelpers.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Modules/ModuleManager.h"

IMPLEMENT_MODULE(FDefaultModuleImpl, WaterLabLagoon)

namespace
{
    // Symmetric horizontal Jacobian. Publication limits its eigenvalues to [0.6,1.4].
    struct FMapping
    {
        FVector2D Offset = FVector2D::ZeroVector;
        FVector2D Gradient = FVector2D::ZeroVector;
        FVector2D Drift = FVector2D::ZeroVector;
        double Height = 0, Speed = 0;
        double XX = 1, XY = 0, YY = 1;

        FVector2D Inverse(FVector2D V) const
        {
            return FVector2D(YY * V.X - XY * V.Y, XX * V.Y - XY * V.X) / (XX * YY - XY * XY);
        }
    };
}

ALagoonSurface::ALagoonSurface()
{
    PrimaryActorTick.bCanEverTick = true;
    PrimaryActorTick.TickGroup = TG_PrePhysics;
    Surface = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("LagoonGrid"));
    SetRootComponent(Surface);
    Surface->SetMobility(EComponentMobility::Movable);
    Surface->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Surface->SetGenerateOverlapEvents(false);
    Surface->SetCastShadow(false);
    Surface->SetEvaluateWorldPositionOffsetInRayTracing(true);
    Profile.Swell     = {16.f, 14.f, 3.0f, 12.f, 0.f};
    Profile.Secondary = {9.f, 9.f, 2.4f, -32.f, 73.f};
    Profile.CrossWave = {5.f, 5.6f, 1.9f, 68.f, 157.f};
    Profile.Chop      = {2.5f, 3.7f, 1.54f, -58.f, 241.f};
}

void ALagoonSurface::OnConstruction(const FTransform& Transform)
{
    Super::OnConstruction(Transform);
    if (!IsRunningCommandlet())
    {
        Publish();
    }
}

void ALagoonSurface::BeginPlay()
{
    Super::BeginPlay();
#if !UE_BUILD_SHIPPING
    FString Mode;
    if (FParse::Value(FCommandLine::Get(), TEXT("LagoonRun="), Mode))
    {
        Run = MakeShared<FLagoonRun>();
        Run->Start(*this, Mode);
    }
#endif
    Publish();
}

void ALagoonSurface::Tick(float DeltaSeconds)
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

void ALagoonSurface::Publish()
{
    UStaticMesh* Grid = bUse50cmGrid ? CoarseGrid.Get() : FineGrid.Get();
    if (!Grid)
    {
        WaterMID = nullptr;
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

    static const FLabWaveProfile Original;
    const FLabWaveProfile& P = bUseOriginalProfile ? Original : Profile;
    const FLabWave* Waves[] = {&P.Swell, &P.Secondary, &P.CrossWave, &P.Chop};
    static const FName Slots[] = {TEXT("Swell"), TEXT("Secondary"), TEXT("CrossWave"), TEXT("Chop")};
    Harmonic = Shape == ELagoonShape::Sharpened ? FMath::Clamp(CrestHarmonic, 0.f, .24f) : 0.f;
    const float Variation = FMath::Clamp(WaveVariation, 0.f, 1.f);
    const float Time = float(SimulationSeconds);
    float Total = 0, Steepness = 0;
    for (int32 I = 0; I < 4; ++I)
    {
        FLabWave W = *Waves[I];
        if (Variation > 0.f)
        {
            const float Group = 1.f + Variation * (0.065f * FMath::Sin(Time * 0.29f) + 0.035f * FMath::Sin(Time * 0.13f + 1.1f));
            const float Local = 1.f + Variation * 0.045f * FMath::Sin(Time * (0.21f + 0.04f * I) + 0.7f * I);
            W.AmplitudeCm *= Group * Local;
            W.WavelengthM *= 1.f + Variation * 0.025f * FMath::Sin(Time * 0.11f + 1.3f * I);
            W.DirectionDegrees += Variation * 1.8f * FMath::Sin(Time * 0.08f + 0.9f * I);
            W.PhaseDegrees += Variation * 6.f * FMath::Sin(Time * 0.17f + 1.4f * I);
        }
        const float A = FMath::Max(W.AmplitudeCm, 0.f);
        const float K = 2.f * UE_PI / (100.f * FMath::Max(1.f, W.WavelengthM));
        const float D = FMath::DegreesToRadians(W.DirectionDegrees);
        Omega[I] = 2.f * UE_PI / FMath::Max(.2f, W.PeriodSeconds);
        const double Angle = FMath::DegreesToRadians(double(W.PhaseDegrees)) - Omega[I] * SimulationSeconds;
        Packed[I] = FLinearColor(K * FMath::Cos(D), K * FMath::Sin(D), A,
            float(FMath::Fmod(Angle, 2.0 * UE_DOUBLE_PI)));
        Total += A;
        Steepness += A * K;
    }
    // Each Gerstner orbit has length <= A*max(1,Q); sharpened Z <= A*(1+h).
    const float Scale = FMath::Clamp(AmplitudeScale, 0.f, 55.f / FMath::Max(.001f, Total * (1 + Harmonic)));
    const float Limit = FMath::Min(55.f / FMath::Max(.001f, Total * Scale),
                                   .4f / FMath::Max(.0001f, Steepness * Scale));
    EffectiveRatio = Shape == ELagoonShape::Gerstner
        ? FMath::Clamp(HorizontalRatio, 0.f, FMath::Min(3.f, Limit)) : 0.f;
    for (int32 I = 0; I < 4; ++I)
    {
        Packed[I].B *= Scale;
    }
    ApplyPublishedParameters(*WaterMID);
}

void ALagoonSurface::ApplyPublishedParameters(UMaterialInstanceDynamic& Dest) const
{
    static const FName Slots[] = {TEXT("Swell"), TEXT("Secondary"), TEXT("CrossWave"), TEXT("Chop")};
    for (int32 I = 0; I < 4; ++I)
    {
        Dest.SetVectorParameterValue(Slots[I], Packed[I]);
    }
    Dest.SetVectorParameterValue(TEXT("WaveShape"), FLinearColor(EffectiveRatio, Harmonic, 0, 0));
    Dest.SetVectorParameterValue(TEXT("WaveOmega"), FLinearColor(Omega[0], Omega[1], Omega[2], Omega[3]));
    const FVector Origin = GetActorLocation();
    Dest.SetVectorParameterValue(TEXT("WaterOrigin"),
        FLinearColor(float(Origin.X), float(Origin.Y), float(Origin.Z), GetActorRotation().Yaw));
    Dest.SetScalarParameterValue(TEXT("SurfaceSeconds"), float(SimulationSeconds));
}

void ALagoonSurface::CopyPublishedWaves(FLinearColor OutPacked[4], float OutOmega[4], float& OutHarmonic,
                                       float& OutRatio, FVector& OutOrigin, float& OutYaw) const
{
    for (int32 I = 0; I < 4; ++I)
    {
        OutPacked[I] = Packed[I];
        OutOmega[I] = Omega[I];
    }
    OutHarmonic = Harmonic;
    OutRatio = EffectiveRatio;
    OutOrigin = GetActorLocation();
    OutYaw = float(GetActorRotation().Yaw);
}

bool ALagoonSurface::SampleWaterSurface(FVector WorldLocation, FLabSurfaceSample& Sample) const
{
    Sample = FLabSurfaceSample();
    const FVector2D Target(GetActorTransform().InverseTransformPosition(WorldLocation));
    if (!WaterMID || Target.GetAbsMax() > 5055.)
    {
        return false;
    }

    FVector2D U = Target;
    for (int32 Iteration = 0; Iteration < 6; ++Iteration)
    {
        FMapping M;
        for (int32 I = 0; I < 4; ++I)
        {
            const FLinearColor& W = Packed[I];
            const FVector2D K(W.R, W.G);
            double S, C;
            FMath::SinCos(&S, &C, (K | U) + W.A);
            const double Dz = W.B * C * (1 + 4 * Harmonic * S);
            M.Height += W.B * (S + Harmonic * (2 * S * S - 1));
            M.Gradient += K * Dz;
            M.Speed -= Omega[I] * Dz;
            if (EffectiveRatio > 0)
            {
                const FVector2D B = K * (EffectiveRatio * W.B / K.Size());
                M.Offset += B * C;
                M.Drift += B * (Omega[I] * S);
                M.XX -= B.X * K.X * S;
                M.XY -= B.X * K.Y * S;
                M.YY -= B.Y * K.Y * S;
            }
        }
        const FVector2D Residual = U + M.Offset - Target;
        if (Residual.SizeSquared() <= 1.e-8)
        {
            if (U.GetAbsMax() > 5000.0001)
            {
                return false;
            }
            const FVector2D G = M.Inverse(M.Gradient);
            Sample.HeightCm = GetActorLocation().Z + M.Height;
            Sample.Normal = GetActorQuat().RotateVector(FVector(-G.X, -G.Y, 1).GetSafeNormal());
            Sample.VerticalSpeedCmPerSec = float(M.Speed - (G | M.Drift));
            return true;
        }
        U -= M.Inverse(Residual);
    }
    return false;
}

void ALagoonSurface::DrawProbes() const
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
