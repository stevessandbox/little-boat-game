#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "StylisedWaves.h"
#include "StylisedOcean.generated.h"

class UMaterialInstanceDynamic;
class UStaticMeshComponent;

/** Isolated SW01 ocean. Publishes one analytical wave clock to rendering and queries. */
UCLASS()
class STYLISEDWATERLAB_API AStylisedOcean : public AActor
{
	GENERATED_BODY()

public:
	AStylisedOcean();
	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual bool ShouldTickIfViewportsOnly() const override { return true; }

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Water")
	TObjectPtr<UStaticMeshComponent> NearSurface;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Water")
	TObjectPtr<UStaticMeshComponent> FarSurface;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Water")
	bool bFreeze = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Transient, Category="Water", meta=(ClampMin="0"))
	double SimulationSeconds = 0.0;

	UFUNCTION(BlueprintPure, Category="Water")
	float SampleHeightCm(FVector WorldLocation) const;

	UFUNCTION(BlueprintPure, Category="Water")
	FVector SampleNormal(FVector WorldLocation) const;

private:
	void Publish();

	UPROPERTY(Transient, DuplicateTransient)
	TObjectPtr<UMaterialInstanceDynamic> NearMID;

	UPROPERTY(Transient, DuplicateTransient)
	TObjectPtr<UMaterialInstanceDynamic> FarMID;

	FLinearColor Packed[StylisedWaves::NumWaves] = {};
	float Omega[StylisedWaves::NumWaves] = {};
};
