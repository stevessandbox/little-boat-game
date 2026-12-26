#include "StylisedBoat.h"

#include "Components/StaticMeshComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "StylisedOcean.h"

namespace
{
	void Spring(double& Value, double& Speed, float Target, float FrequencyHz, float Damping, float Dt)
	{
		const double Omega = 2.0 * UE_DOUBLE_PI * FrequencyHz;
		Speed += (Omega * Omega * (Target - Value) - 2.0 * Damping * Omega * Speed) * Dt;
		Value += Speed * Dt;
	}
}

AStylisedBoat::AStylisedBoat()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PostPhysics;

	USceneComponent* Root = CreateDefaultSubobject<USceneComponent>(TEXT("Waterline"));
	SetRootComponent(Root);
	Root->SetMobility(EComponentMobility::Movable);

	Hull = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Hull"));
	Hull->SetupAttachment(Root);
	Hull->SetMobility(EComponentMobility::Movable);
	Hull->SetCollisionEnabled(ECollisionEnabled::NoCollision);

	Wake = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Wake"));
	Wake->SetupAttachment(Root);
	Wake->SetMobility(EComponentMobility::Movable);
	Wake->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Wake->SetCastShadow(false);
	Wake->SetRelativeLocation(FVector(-360.f, 0.f, 22.f));
	Wake->SetRelativeScale3D(FVector(1.8f, 1.3f, 1.f));
}

void AStylisedBoat::BeginPlay()
{
	Super::BeginPlay();
	if (Ocean)
	{
		AddTickPrerequisiteActor(Ocean);
	}
}

void AStylisedBoat::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	UpdatePose(DeltaSeconds);
}

float AStylisedBoat::PathSpeed(double TimeSeconds) const
{
	const float Cycle = 22.f;
	const float Phase = float(FMath::Fmod(TimeSeconds, double(Cycle)));
	if (Phase < 14.f)
	{
		return CruiseSpeedCm;
	}
	if (Phase < 17.f)
	{
		return CruiseSpeedCm * (1.f - (Phase - 14.f) / 3.f);
	}
	if (Phase < 19.f)
	{
		return 0.f;
	}
	return CruiseSpeedCm * ((Phase - 19.f) / 3.f);
}

namespace
{
	float PathDistanceCm(double TimeSeconds, float CruiseSpeedCm)
	{
		const float Cycle = 22.f;
		const int32 Cycles = int32(FMath::FloorToDouble(TimeSeconds / Cycle));
		const float Phase = float(TimeSeconds - Cycles * Cycle);
		const float CycleDistance = CruiseSpeedCm * (14.f + 1.5f + 0.f + 1.5f);
		float Distance = Cycles * CycleDistance;
		if (Phase < 14.f)
		{
			Distance += CruiseSpeedCm * Phase;
		}
		else if (Phase < 17.f)
		{
			const float T = Phase - 14.f;
			Distance += CruiseSpeedCm * 14.f + CruiseSpeedCm * (T - T * T / 6.f);
		}
		else if (Phase < 19.f)
		{
			Distance += CruiseSpeedCm * 15.5f;
		}
		else
		{
			const float T = Phase - 19.f;
			Distance += CruiseSpeedCm * 15.5f + CruiseSpeedCm * (T * T / 6.f);
		}
		return Distance;
	}
}

void AStylisedBoat::UpdatePose(float DeltaSeconds)
{
	if (!Ocean)
	{
		return;
	}

	const double TimeSeconds = Ocean->SimulationSeconds;
	CurrentSpeedCm = PathSpeed(TimeSeconds);

	const float Circumference = UE_PI * (PathRadiusXCm + PathRadiusYCm);
	const float Angle = Circumference > 1.f
		? PathDistanceCm(TimeSeconds, CruiseSpeedCm) / Circumference * 2.f * UE_PI
		: 0.f;
	const FVector Location(
		PathRadiusXCm * FMath::Cos(Angle),
		PathRadiusYCm * FMath::Sin(Angle),
		0.f);
	const FVector Tangent(
		-PathRadiusXCm * FMath::Sin(Angle),
		PathRadiusYCm * FMath::Cos(Angle),
		0.f);
	const float Yaw = FMath::RadiansToDegrees(FMath::Atan2(Tangent.Y, Tangent.X));
	const FRotator Heading(0.f, Yaw, 0.f);

	const FVector Forward = Heading.RotateVector(FVector(180.f, 0.f, 0.f));
	const FVector Right = Heading.RotateVector(FVector(0.f, 90.f, 0.f));
	const float Bow = Ocean->SampleHeightCm(Location + Forward);
	const float Stern = Ocean->SampleHeightCm(Location - Forward);
	const float Port = Ocean->SampleHeightCm(Location - Right);
	const float Starboard = Ocean->SampleHeightCm(Location + Right);
	const float Height = 0.25f * (Bow + Stern + Port + Starboard);
	const float TargetPitch = FMath::RadiansToDegrees(FMath::Atan2(Bow - Stern, 360.f));
	const float TargetRoll = FMath::RadiansToDegrees(FMath::Atan2(Starboard - Port, 180.f));

	if (!bPoseInitialized)
	{
		Pose = FVector(Height, TargetPitch, TargetRoll);
		PoseVelocity = FVector::ZeroVector;
		bPoseInitialized = true;
	}
	else
	{
		Spring(Pose.X, PoseVelocity.X, Height, 1.45f, 0.88f, DeltaSeconds);
		Spring(Pose.Y, PoseVelocity.Y, TargetPitch, 1.15f, 0.92f, DeltaSeconds);
		Spring(Pose.Z, PoseVelocity.Z, TargetRoll, 1.05f, 0.94f, DeltaSeconds);
	}

	SetActorLocationAndRotation(
		FVector(Location.X, Location.Y, Pose.X),
		FRotator(Pose.Y, Yaw, Pose.Z));

	const float WakeAmount = FMath::Clamp(CurrentSpeedCm / FMath::Max(CruiseSpeedCm, 1.f), 0.f, 1.f);
	Wake->SetRelativeScale3D(FVector(0.55f + 1.35f * WakeAmount, 0.70f + 0.55f * WakeAmount, 1.f));
	Wake->SetVisibility(WakeAmount > 0.04f);
	if (!WakeMID || Wake->GetMaterial(0) != WakeMID)
	{
		WakeMID = Wake->CreateDynamicMaterialInstance(0);
	}
	if (WakeMID)
	{
		WakeMID->SetScalarParameterValue(TEXT("WakeAmount"), WakeAmount);
	}
}
