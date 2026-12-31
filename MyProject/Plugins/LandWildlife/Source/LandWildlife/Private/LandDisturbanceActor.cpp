#include "LandDisturbanceActor.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "UObject/ConstructorHelpers.h"

ALandDisturbanceActor::ALandDisturbanceActor()
{
	PrimaryActorTick.bCanEverTick = true;
	Marker = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Marker"));
	RootComponent = Marker;
	Marker->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Marker->SetCastShadow(false);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Sphere(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	if (Sphere.Succeeded()) Marker->SetStaticMesh(Sphere.Object);
	Marker->SetRelativeScale3D(FVector(0.35f));
	Tags.Add(TEXT("LandDisturbance"));
}

void ALandDisturbanceActor::BeginPlay()
{
	Super::BeginPlay();
	SetActorLocation(Start);
	Marker->SetVisibility(bShowMarker);
	DelayLeft = AutoStartDelay;
	if (!bAutoStart) DelayLeft = -1.f;
}

void ALandDisturbanceActor::StartPass()
{
	bMoving = true;
	Target = (FVector::DistSquared(GetActorLocation(), End) < FVector::DistSquared(GetActorLocation(), Start)) ? Start : End;
}

void ALandDisturbanceActor::StopPass()
{
	bMoving = false;
	DelayLeft = -1.f;
}

void ALandDisturbanceActor::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!bMoving && DelayLeft >= 0.f)
	{
		DelayLeft -= DeltaSeconds;
		if (DelayLeft <= 0.f)
		{
			DelayLeft = -1.f;
			StartPass();
		}
	}
	if (!bMoving) return;
	FVector P = GetActorLocation();
	FVector To = Target - P;
	To.Z = 0;
	const float Dist = To.Size();
	if (Dist <= Speed * DeltaSeconds)
	{
		SetActorLocation(FVector(Target.X, Target.Y, P.Z));
		if (bLoop) Target = (Target - End).IsNearlyZero() ? Start : End;
		else bMoving = false;
		return;
	}
	P += To.GetSafeNormal() * Speed * DeltaSeconds;
	SetActorLocation(P);
	SetActorRotation(To.Rotation());
}
