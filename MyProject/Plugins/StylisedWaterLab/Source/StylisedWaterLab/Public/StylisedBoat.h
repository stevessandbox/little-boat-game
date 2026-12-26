#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "StylisedBoat.generated.h"

class AStylisedOcean;
class UMaterialInstanceDynamic;
class UStaticMeshComponent;

/** One representative boat: wave bobbing, a looping sail path, and a speed-driven wake. */
UCLASS()
class STYLISEDWATERLAB_API AStylisedBoat : public AActor
{
	GENERATED_BODY()

public:
	AStylisedBoat();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual bool ShouldTickIfViewportsOnly() const override { return true; }

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Boat")
	TObjectPtr<UStaticMeshComponent> Hull;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Boat")
	TObjectPtr<UStaticMeshComponent> Wake;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Boat")
	TObjectPtr<AStylisedOcean> Ocean;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Boat")
	float CruiseSpeedCm = 420.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Boat")
	float PathRadiusXCm = 7800.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Boat")
	float PathRadiusYCm = 6200.f;

	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Transient, Category="Boat")
	float CurrentSpeedCm = 0.f;

private:
	void UpdatePose(float DeltaSeconds);
	float PathSpeed(double TimeSeconds) const;

	UPROPERTY(Transient, DuplicateTransient)
	TObjectPtr<UMaterialInstanceDynamic> WakeMID;

	FVector Pose = FVector::ZeroVector;
	FVector PoseVelocity = FVector::ZeroVector;
	bool bPoseInitialized = false;
};
