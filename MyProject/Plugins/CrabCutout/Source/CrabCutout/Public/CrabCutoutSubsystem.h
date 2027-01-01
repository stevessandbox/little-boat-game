#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "CrabCutoutSubsystem.generated.h"

class ACrabCutoutRig;
class ALandWildlifeManager;
class UInstancedStaticMeshComponent;
class UMaterialInterface;
class UStaticMesh;

/**
 * Isolated Prototype 16 runtime. Follows LandWildlife crabs, hides the 3D
 * crab instances, and draws complete pose sprites. Does not save maps.
 */
UCLASS()
class CRABCUTOUT_API UCrabCutoutSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;
	virtual bool IsTickableInEditor() const override { return false; }

private:
	bool IsPrototypeMap() const;
	bool EnsureAssets();
	void HideSourceCrabs(bool bHide);
	bool IsCrabBody(const UInstancedStaticMeshComponent* Component) const;
	void SyncRigs();
	void ClearRigs();
	bool ReadAnimal(
		int32 Index,
		FVector& Location,
		float& FaceYaw,
		float& SizeCm,
		float& Phase,
		float& Gait,
		float& Speed,
		float& Fear,
		int32& State) const;
	FVector CameraLocation() const;

	UPROPERTY(Transient) TObjectPtr<UStaticMesh> Plane;
	UPROPERTY(Transient) TObjectPtr<UMaterialInterface> ShadowMat;
	UPROPERTY(Transient) TObjectPtr<UMaterialInterface> IdleMat;
	UPROPERTY(Transient) TObjectPtr<UMaterialInterface> ScuttleAMat;
	UPROPERTY(Transient) TObjectPtr<UMaterialInterface> ScuttleBMat;
	UPROPERTY(Transient) TObjectPtr<UMaterialInterface> AlertMat;
	UPROPERTY(Transient) TObjectPtr<UMaterialInterface> ThreatMat;
	UPROPERTY(Transient) TObjectPtr<UMaterialInterface> RetreatMat;
	UPROPERTY(Transient) TArray<TObjectPtr<ACrabCutoutRig>> Rigs;

	bool bAssetsReady = false;
	bool bLoggedMissing = false;
	bool bHidSource = false;
};
