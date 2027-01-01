#include "CrabStrideRig.h"

#include "Animation/AnimSequence.h"
#include "Components/SceneComponent.h"
#include "Components/SkeletalMeshComponent.h"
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
	MeshComp->SetAnimationMode(EAnimationMode::AnimationSingleNode);
	MeshComp->SetupAttachment(Root);
	MeshComp->RegisterComponent();

	bBuilt = true;
	PlayClip(IdleAnim, true);
}

void ACrabStrideRig::PlayClip(UAnimSequence* Clip, bool bLoop)
{
	if (!MeshComp || !Clip)
	{
		return;
	}
	MeshComp->PlayAnimation(Clip, bLoop);
}

void ACrabStrideRig::Follow(
	float DeltaTime,
	const FVector& Location,
	float FaceYaw,
	float SizeCm,
	float Gait,
	float Speed)
{
	if (!bBuilt || !MeshComp)
	{
		return;
	}

	if (!bWalking && DisplayYaw == 0.f)
	{
		DisplayYaw = FaceYaw;
	}

	// Turn the body gradually. Legs keep cycling from the walk clip.
	DisplayYaw = FMath::FixedTurn(DisplayYaw, FaceYaw, 200.f * DeltaTime);
	const float Scale = FMath::Max(SizeCm / 32.f, 0.25f);
	SetActorLocationAndRotation(Location, FRotator(0.f, DisplayYaw, 0.f));
	SetActorScale3D(FVector(Scale));

	const bool bShouldWalk = Gait > 0.18f || Speed > 6.f;
	if (bShouldWalk != bWalking)
	{
		PlayClip(bShouldWalk ? WalkAnim : IdleAnim, true);
		bWalking = bShouldWalk;
	}

	if (MeshComp)
	{
		const float Rate = bWalking ? FMath::Clamp(0.55f + Speed / 70.f, 0.55f, 1.85f) : 1.f;
		MeshComp->SetPlayRate(Rate);
	}
}
