#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "ShoreBirdTypes.h"
#include "ShoreBirdRig.generated.h"

class UAnimSequence;
class UMaterialInterface;
class USceneComponent;
class UShoreBirdAnimInstance;
class USkeletalMesh;
class USkeletalMeshComponent;

/** One Prototype 18 shore bird. Follows the manager with a skeletal mesh. */
UCLASS()
class SHOREBIRD_API AShoreBirdRig : public AActor
{
	GENERATED_BODY()

public:
	AShoreBirdRig();

	void Build(
		USkeletalMesh* Mesh,
		UMaterialInterface* Material,
		UAnimSequence* Idle,
		UAnimSequence* Hop,
		UAnimSequence* Fly);
	void Follow(
		float DeltaTime,
		const FVector& Location,
		float FaceYaw,
		float SizeCm,
		float Speed,
		EBirdState State);

private:
	UPROPERTY(Transient) TObjectPtr<USceneComponent> Root;
	UPROPERTY(Transient) TObjectPtr<USkeletalMeshComponent> MeshComp;
	UPROPERTY(Transient) TObjectPtr<UAnimSequence> IdleAnim;
	UPROPERTY(Transient) TObjectPtr<UAnimSequence> HopAnim;
	UPROPERTY(Transient) TObjectPtr<UAnimSequence> FlyAnim;
	UPROPERTY(Transient) TObjectPtr<UShoreBirdAnimInstance> Anim;

	float DisplayYaw = 0.f;
	float HopWeight = 0.f;
	float FlyWeight = 0.f;
	float LeanRoll = 0.f;
	bool bBuilt = false;
	bool bHasYaw = false;
};
