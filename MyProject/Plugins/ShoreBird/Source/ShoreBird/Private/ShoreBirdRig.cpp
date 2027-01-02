#include "ShoreBirdRig.h"

#include "Animation/AnimSequence.h"
#include "Components/SceneComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Materials/MaterialInterface.h"
#include "ShoreBirdAnimInstance.h"

AShoreBirdRig::AShoreBirdRig()
{
	PrimaryActorTick.bCanEverTick = false;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);
	SetActorEnableCollision(false);
}

void AShoreBirdRig::Build(
	USkeletalMesh* Mesh,
	UMaterialInterface* Material,
	UAnimSequence* Idle,
	UAnimSequence* Hop,
	UAnimSequence* Fly)
{
	if (bBuilt || !Mesh)
	{
		return;
	}

	IdleAnim = Idle;
	HopAnim = Hop;
	FlyAnim = Fly;

	MeshComp = NewObject<USkeletalMeshComponent>(this, TEXT("Mesh"));
	MeshComp->SetSkeletalMesh(Mesh);
	if (Material)
	{
		MeshComp->SetMaterial(0, Material);
	}
	MeshComp->SetMobility(EComponentMobility::Movable);
	MeshComp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	MeshComp->SetCanEverAffectNavigation(false);
	MeshComp->SetGenerateOverlapEvents(false);
	MeshComp->SetCastShadow(true);
	MeshComp->bCastDynamicShadow = true;
	MeshComp->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	MeshComp->SetAnimationMode(EAnimationMode::AnimationBlueprint);
	MeshComp->SetAnimInstanceClass(UShoreBirdAnimInstance::StaticClass());
	MeshComp->SetupAttachment(Root);
	MeshComp->RegisterComponent();

	Anim = Cast<UShoreBirdAnimInstance>(MeshComp->GetAnimInstance());
	if (Anim)
	{
		Anim->Configure(IdleAnim, HopAnim, FlyAnim);
	}
	bBuilt = true;
}

void AShoreBirdRig::Follow(
	float DeltaTime,
	const FVector& Location,
	float FaceYaw,
	float SizeCm,
	float Speed,
	EBirdState State)
{
	if (!bBuilt || !MeshComp)
	{
		return;
	}

	if (!bHasYaw)
	{
		DisplayYaw = FaceYaw;
		bHasYaw = true;
	}

	const float YawError = FMath::Abs(FMath::FindDeltaAngleDegrees(DisplayYaw, FaceYaw));
	const float TurnRate = FMath::Clamp(240.f + YawError * 5.f, 240.f, 780.f);
	const float PrevYaw = DisplayYaw;
	DisplayYaw = FMath::FixedTurn(DisplayYaw, FaceYaw, TurnRate * DeltaTime);
	const float YawStep = FMath::FindDeltaAngleDegrees(PrevYaw, DisplayYaw);

	const float Scale = FMath::Max(SizeCm / 22.f, 0.25f);
	SetActorLocationAndRotation(Location, FRotator(0.f, DisplayYaw, 0.f));
	SetActorScale3D(FVector(Scale));

	const bool bAir = State == EBirdState::Takeoff || State == EBirdState::Fly || State == EBirdState::Land;
	const float TargetLean = bAir ? FMath::Clamp(YawStep * 2.2f, -12.f, 12.f) : FMath::Clamp(YawStep * 1.1f, -6.f, 6.f);
	LeanRoll = FMath::FInterpTo(LeanRoll, TargetLean, DeltaTime, 8.f);
	const float Pitch = State == EBirdState::Takeoff ? -12.f : (State == EBirdState::Land ? 10.f : (State == EBirdState::Fly ? -4.f : 0.f));
	MeshComp->SetRelativeRotation(FRotator(Pitch, 0.f, LeanRoll));

	const bool bHop = State == EBirdState::Hop;
	HopWeight = FMath::FInterpConstantTo(HopWeight, bHop ? 1.f : 0.f, DeltaTime, 5.5f);
	FlyWeight = FMath::FInterpConstantTo(FlyWeight, bAir ? 1.f : 0.f, DeltaTime, 6.5f);

	if (!Anim)
	{
		Anim = Cast<UShoreBirdAnimInstance>(MeshComp->GetAnimInstance());
		if (Anim)
		{
			Anim->Configure(IdleAnim, HopAnim, FlyAnim);
		}
	}
	if (Anim)
	{
		Anim->SetHopWeight(HopWeight);
		Anim->SetFlyWeight(FlyWeight);
		Anim->SetHopRate(FMath::Clamp(Speed / 70.f, 0.7f, 1.8f));
		Anim->SetFlyRate(State == EBirdState::Takeoff ? 1.35f : (State == EBirdState::Land ? 0.85f : 1.1f));
	}
}
