#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "CrabStrideSubsystem.generated.h"

class ACrabStrideRig;
class ALandWildlifeManager;
class UAnimSequence;
class UInstancedStaticMeshComponent;
class UMaterialInterface;
class USkeletalMesh;

/**
 * Isolated Prototype 17 runtime. Hides the static crab instances and draws
 * skeletal crabs that keep walking while the body turns. Does not save maps.
 */
UCLASS()
class CRABSTRIDE_API UCrabStrideSubsystem : public UTickableWorldSubsystem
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
	void SyncRigs(float DeltaTime);
	void ClearRigs();
	bool ReadAnimal(
		int32 Index,
		FVector& Location,
		float& FaceYaw,
		float& SizeCm,
		float& Gait,
		float& Speed,
		bool& bSheltering) const;

	UPROPERTY(Transient) TObjectPtr<USkeletalMesh> Mesh;
	UPROPERTY(Transient) TObjectPtr<UMaterialInterface> Material;
	UPROPERTY(Transient) TObjectPtr<UAnimSequence> WalkAnim;
	UPROPERTY(Transient) TObjectPtr<UAnimSequence> IdleAnim;
	UPROPERTY(Transient) TArray<TObjectPtr<ACrabStrideRig>> Rigs;

	bool bAssetsReady = false;
	bool bLoggedMissing = false;
	bool bHidSource = false;
};
