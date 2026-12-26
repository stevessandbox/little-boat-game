#include "StylisedOcean.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"

AStylisedOcean::AStylisedOcean()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PrePhysics;

	NearSurface = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("NearSurface"));
	SetRootComponent(NearSurface);
	NearSurface->SetMobility(EComponentMobility::Movable);
	NearSurface->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	NearSurface->SetGenerateOverlapEvents(false);
	NearSurface->SetCastShadow(false);

	FarSurface = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("FarSurface"));
	FarSurface->SetupAttachment(NearSurface);
	FarSurface->SetMobility(EComponentMobility::Movable);
	FarSurface->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	FarSurface->SetGenerateOverlapEvents(false);
	FarSurface->SetCastShadow(false);
}

void AStylisedOcean::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	Publish();
}

void AStylisedOcean::BeginPlay()
{
	Super::BeginPlay();
	Publish();
}

void AStylisedOcean::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!bFreeze)
	{
		SimulationSeconds += DeltaSeconds;
	}
	Publish();
}

void AStylisedOcean::Publish()
{
	FStylisedWave Waves[StylisedWaves::NumWaves];
	StylisedWaves::DefaultProfile(Waves);
	for (int32 Index = 0; Index < StylisedWaves::NumWaves; ++Index)
	{
		StylisedWaves::Pack(Waves[Index], SimulationSeconds, Packed[Index], Omega[Index]);
	}

	auto EnsureMID = [](UStaticMeshComponent* Component, TObjectPtr<UMaterialInstanceDynamic>& MID)
	{
		if (!Component || !Component->GetStaticMesh())
		{
			MID = nullptr;
			return;
		}
		if (!MID || Component->GetMaterial(0) != MID)
		{
			UMaterialInterface* Source = Component->GetMaterial(0);
			if (!Source)
			{
				Source = Component->GetStaticMesh()->GetMaterial(0);
			}
			MID = Component->CreateDynamicMaterialInstance(0, Source);
		}
	};

	EnsureMID(NearSurface, NearMID);
	EnsureMID(FarSurface, FarMID);

	static const FName Slots[] = {TEXT("Swell"), TEXT("Secondary"), TEXT("CrossWave"), TEXT("Chop")};
	auto Apply = [&](UMaterialInstanceDynamic* MID)
	{
		if (!MID)
		{
			return;
		}
		for (int32 Index = 0; Index < StylisedWaves::NumWaves; ++Index)
		{
			MID->SetVectorParameterValue(Slots[Index], Packed[Index]);
		}
		MID->SetScalarParameterValue(TEXT("SurfaceSeconds"), float(SimulationSeconds));
	};
	Apply(NearMID);
	Apply(FarMID);
}

float AStylisedOcean::SampleHeightCm(FVector WorldLocation) const
{
	return StylisedWaves::Sample(Packed, FVector2D(WorldLocation.X, WorldLocation.Y)).HeightCm;
}

FVector AStylisedOcean::SampleNormal(FVector WorldLocation) const
{
	return StylisedWaves::Sample(Packed, FVector2D(WorldLocation.X, WorldLocation.Y)).Normal;
}
