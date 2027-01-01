#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "CrabCutoutRig.generated.h"

class UMaterialInterface;
class USceneComponent;
class UStaticMesh;
class UStaticMeshComponent;

UENUM()
enum class ECrabCutoutPose : uint8
{
	Idle,
	ScuttleA,
	ScuttleB,
	Alert,
	Threat,
	Retreat
};

/** One complete pose-sprite crab. Pose switching replaces articulated cards. */
UCLASS()
class CRABCUTOUT_API ACrabCutoutRig : public AActor
{
	GENERATED_BODY()

public:
	ACrabCutoutRig();

	void Build(
		UStaticMesh* Plane,
		UMaterialInterface* ShadowMat,
		UMaterialInterface* IdleMat,
		UMaterialInterface* ScuttleAMat,
		UMaterialInterface* ScuttleBMat,
		UMaterialInterface* AlertMat,
		UMaterialInterface* ThreatMat,
		UMaterialInterface* RetreatMat);

	void Pose(
		const FVector& Location,
		float FaceYaw,
		float SizeCm,
		float Phase,
		float Gait,
		float Speed,
		float Fear,
		int32 State,
		const FVector& CameraLocation);

private:
	UMaterialInterface* MaterialForPose(ECrabCutoutPose Pose) const;
	ECrabCutoutPose ChoosePose(float Phase, float Gait, float Speed, float Fear, int32 State) const;

	UPROPERTY(Transient) TObjectPtr<USceneComponent> Root;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Shadow;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Sprite;
	UPROPERTY(Transient) TObjectPtr<UMaterialInterface> IdleMat;
	UPROPERTY(Transient) TObjectPtr<UMaterialInterface> ScuttleAMat;
	UPROPERTY(Transient) TObjectPtr<UMaterialInterface> ScuttleBMat;
	UPROPERTY(Transient) TObjectPtr<UMaterialInterface> AlertMat;
	UPROPERTY(Transient) TObjectPtr<UMaterialInterface> ThreatMat;
	UPROPERTY(Transient) TObjectPtr<UMaterialInterface> RetreatMat;

	ECrabCutoutPose CurrentPose = ECrabCutoutPose::Idle;
	bool bBuilt = false;
};
