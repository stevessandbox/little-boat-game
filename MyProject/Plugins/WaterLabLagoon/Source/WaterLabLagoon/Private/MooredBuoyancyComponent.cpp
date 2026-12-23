#include "MooredBuoyancyComponent.h"

#include "DrawDebugHelpers.h"
#include "LagoonSurface.h"

namespace
{
    void Spring(double& Value, double& Speed, double Target, const FFloatResponse& Response, double Dt)
    {
        const double Omega = 2. * UE_DOUBLE_PI * FMath::Clamp(Response.FrequencyHz, .1f, 4.f);
        const double Damping = FMath::Clamp(Response.DampingRatio, .2f, 1.5f);
        Speed += (Omega * Omega * (Target - Value) - 2. * Damping * Omega * Speed) * Dt;
        Value += Speed * Dt;
    }
}

UMooredBuoyancyComponent::UMooredBuoyancyComponent()
{
    PrimaryComponentTick.bCanEverTick = true;
    PrimaryComponentTick.TickGroup = TG_PostPhysics;
    // Inset from coast.boat() at z=0. Narrow bow and stern carry less area.
    Stations = {
        {{155, -18}, .50f}, {{155, 18}, .50f},
        {{ 75, -58}, .90f}, {{ 75, 58}, .90f},
        {{-48, -68}, 1.0f}, {{-48, 68}, 1.0f},
        {{-145,-44}, .70f}, {{-145,44}, .70f}
    };
}

void UMooredBuoyancyComponent::BeginPlay()
{
    Super::BeginPlay();
    if (IsValid(Water))
    {
        AddTickPrerequisiteActor(Water);
    }
    else
    {
        UE_LOG(LogTemp, Warning, TEXT("No lagoon assigned to %s; holding pose"), *GetNameSafe(GetOwner()));
    }
}

bool UMooredBuoyancyComponent::FitWaterplane(const FVector& Origin, double Yaw)
{
    const FQuat Heading(FVector::UpVector, FMath::DegreesToRadians(Yaw));
    const FVector Scale = GetOwner()->GetActorScale3D();
    double Weight = 0, XX = 0, XY = 0, YY = 0, XZ = 0, YZ = 0;
    FVector Mean = FVector::ZeroVector;
    for (const FHullStation& Station : Stations)
    {
        if (Station.Weight <= 0)
        {
            continue;
        }
        // Use the horizontal footprint. Feeding last frame's tilt back into
        // sampling would make the solution depend on the rendered mesh pose.
        FVector Point(Station.LocalCm.X * Scale.X, Station.LocalCm.Y * Scale.Y, 0);
        FVector World = Origin + Heading.RotateVector(Point);
        FLabSurfaceSample Surface;
        if (!Water->SampleWaterSurface(World, Surface) || !FMath::IsFinite(Surface.HeightCm))
        {
            return false;
        }
        Point.Z = Surface.HeightCm;
        if (bShowStations)
        {
            World.Z = Point.Z;
            DrawDebugSphere(GetWorld(), World, 6, 10, FColor::Cyan);
            DrawDebugLine(GetWorld(), World, World + 40 * Surface.Normal, FColor::Yellow, false, 0, 0, 2);
        }

        // Online weighted centred moments; no frame allocations or symmetry assumption.
        const FVector D = Point - Mean;
        Weight += Station.Weight;
        Mean += D * (Station.Weight / Weight);
        const FVector E = (Point - Mean) * Station.Weight;
        XX += D.X * E.X;
        XY += D.X * E.Y;
        YY += D.Y * E.Y;
        XZ += D.X * E.Z;
        YZ += D.Y * E.Z;
    }
    const double Det = XX * YY - XY * XY;
    if (Weight <= 0 || Det <= 1.e-8 * FMath::Square(XX + YY))
    {
        return false; // No unique supporting plane, e.g. collinear stations.
    }
    const double SX = (XZ * YY - YZ * XY) / Det;
    const double SY = (YZ * XX - XZ * XY) / Det;
    const double P = FMath::Atan(SX);
    // UE positive pitch raises +X, positive roll lowers +Y.
    const double R = -FMath::Atan(SY * FMath::Cos(P));
    const double Limit = FMath::Clamp(MaxTiltDegrees, 0.f, 40.f);
    TargetHeightCm = Mean.Z - SX * Mean.X - SY * Mean.Y + WaterlineOffsetCm;
    TargetRotation = FRotator(
        FMath::Clamp(FMath::RadiansToDegrees(P) * FMath::Clamp(PitchGain, 0.f, 1.f), -Limit, Limit),
        Yaw,
        FMath::Clamp(FMath::RadiansToDegrees(R) * FMath::Clamp(RollGain, 0.f, 1.f), -Limit, Limit));
    return FMath::IsFinite(TargetHeightCm) && !TargetRotation.ContainsNaN();
}

void UMooredBuoyancyComponent::TickComponent(float DeltaTime, ELevelTick TickType,
                                             FActorComponentTickFunction* ThisTickFunction)
{
    Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
    AActor* Owner = GetOwner();
    const FVector Origin = Owner->GetActorLocation();
    const double Yaw = Owner->GetActorRotation().Yaw;
    bValidContact = IsValid(Water) && FitWaterplane(Origin, Yaw);
    if (!bValidContact)
    {
        Velocity = FVector::ZeroVector;
        PreviousTarget = Pose;
        if (IsValid(Water))
        {
            LastTime = Water->SimulationSeconds;
        }
        return;
    }

    const double Now = Water->SimulationSeconds;
    const double Elapsed = Now - LastTime;
    LastTime = Now;
    const FVector Target(TargetHeightCm, TargetRotation.Pitch, TargetRotation.Roll);
    if (!bInitialized)
    {
        Pose = Target;
        bInitialized = true;
    }
    else if (Elapsed <= 0)
    {
        // A frozen wave clock freezes the boat too. Don't integrate backwards on seek.
        if (Elapsed < 0)
        {
            Velocity = FVector::ZeroVector;
            PreviousTarget = Pose;
        }
        return;
    }
    else
    {
        const double Dt = FMath::Min(Elapsed, .1);
        const int32 Steps = FMath::Clamp(FMath::CeilToInt(Dt * 120. - 1.e-6), 1, 12);
        for (int32 I = 1; I <= Steps; ++I)
        {
            const FVector Next = FMath::Lerp(PreviousTarget, Target, double(I) / Steps);
            Spring(Pose.X, Velocity.X, Next.X, Heave, Dt / Steps);
            Spring(Pose.Y, Velocity.Y, Next.Y, Pitch, Dt / Steps);
            Spring(Pose.Z, Velocity.Z, Next.Z, Roll, Dt / Steps);
        }
    }
    PreviousTarget = Target;
    Owner->SetActorLocationAndRotation(FVector(Origin.X, Origin.Y, Pose.X), FRotator(Pose.Y, Yaw, Pose.Z));
}
