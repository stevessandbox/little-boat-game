#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "CrabStrideRig.generated.h"

class UAnimSequence;
class UMaterialInterface;
class USceneComponent;
class USkeletalMesh;
class USkeletalMeshComponent;

/** One Prototype 17 crab. Follows LandWildlife and keeps the legs cycling through turns. */
UCLASS()
class CRABSTRIDE_API ACrabStrideRig : public AActor
{
	GENERATED_BODY()

public:
	ACrabStrideRig();

	void Build(USkeletalMesh* Mesh, UMaterialInterface* Material, UAnimSequence* Walk, UAnimSequence* Idle);
	void Follow(
		float DeltaTime,
		const FVector& Location,
		float FaceYaw,
		float SizeCm,
		float Gait,
		float Speed);

private:
	void PlayClip(UAnimSequence* Clip, bool bLoop);

	UPROPERTY(Transient) TObjectPtr<USceneComponent> Root;
	UPROPERTY(Transient) TObjectPtr<USkeletalMeshComponent> MeshComp;
	UPROPERTY(Transient) TObjectPtr<UAnimSequence> WalkAnim;
	UPROPERTY(Transient) TObjectPtr<UAnimSequence> IdleAnim;

	float DisplayYaw = 0.f;
	bool bBuilt = false;
	bool bWalking = false;
};
