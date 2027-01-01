#include "CrabStrideRig.h"

#include "Animation/AnimSequence.h"
#include "Components/SceneComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "CrabStrideAnimInstance.h"
#include "Engine/SkeletalMesh.h"
#include "Materials/MaterialInterface.h"

ACrabStrideRig::ACrabStrideRig()
{
	PrimaryActorTick.bCanEverTick = false;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);
	SetActorEnableCollision(false);
}

void ACrabStrideRig::Build(USkeletalMesh* Mesh, UMaterialInterface* Material, UAnimSequence* Walk, UAnimSequence* Idle)
{
	if (bBuilt || !Mesh)
	{
		return;
	}

	WalkAnim = Walk;
	IdleAnim = Idle;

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
	MeshComp->SetAnimInstanceClass(UCrabStrideAnimInstance::StaticClass());
	MeshComp->SetupAttachment(Root);
	MeshComp->RegisterComponent();

	Anim = Cast<UCrabStrideAnimInstance>(MeshComp->GetAnimInstance());
	if (Anim)
	{
		Anim->Configure(IdleAnim, WalkAnim);
	}

	bBuilt = true;
}

void ACrabStrideRig::Follow(
	float DeltaTime,
	const FVector& Location,
	float FaceYaw,
	float SizeCm,
	float Gait,
	float Speed,
	bool bSheltering)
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
	// LandWildlife already turns Face at 220 deg/s. Catch up faster than that so the
	// body stays with the path and does not slide, while still avoiding a snap spin.
	const float TurnRate = FMath::Clamp(280.f + YawError * 4.f, 280.f, 720.f);
	const float PrevYaw = DisplayYaw;
	DisplayYaw = FMath::FixedTurn(DisplayYaw, FaceYaw, TurnRate * DeltaTime);
	const float YawStep = FMath::FindDeltaAngleDegrees(PrevYaw, DisplayYaw);

	const float Scale = FMath::Max(SizeCm / 32.f, 0.25f);
	SetActorLocationAndRotation(Location, FRotator(0.f, DisplayYaw, 0.f));
	SetActorScale3D(FVector(Scale));

	const float TargetLean = FMath::Clamp(YawStep * 1.6f, -7.f, 7.f);
	LeanRoll = FMath::FInterpTo(LeanRoll, TargetLean, DeltaTime, 8.f);
	MeshComp->SetRelativeRotation(FRotator(0.f, 0.f, LeanRoll));

	const bool bShouldWalk = !bSheltering && (Gait > 0.12f || Speed > 5.f);
	const float TargetWeight = bShouldWalk ? 1.f : 0.f;
	WalkWeight = FMath::FInterpConstantTo(WalkWeight, TargetWeight, DeltaTime, 4.2f);

	if (!Anim)
	{
		Anim = Cast<UCrabStrideAnimInstance>(MeshComp->GetAnimInstance());
		if (Anim)
		{
			Anim->Configure(IdleAnim, WalkAnim);
		}
	}
	if (Anim)
	{
		Anim->SetWalkWeight(WalkWeight);
		const float Rate = FMath::Clamp(Speed / 55.f, 0.50f, 2.15f);
		Anim->SetWalkRate(bShouldWalk || WalkWeight > 0.05f ? Rate : 1.f);
	}
}
