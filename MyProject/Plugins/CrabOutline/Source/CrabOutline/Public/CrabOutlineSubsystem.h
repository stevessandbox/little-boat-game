#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "CrabOutlineSubsystem.generated.h"

class APostProcessVolume;
class UInstancedStaticMeshComponent;
class UMaterialInstanceDynamic;
class UMaterialInterface;

/**
 * Isolated runtime helper for the crab outline experiment.
 * Enables Custom Depth stencil on beach-crab instanced meshes and adds a
 * transient post-process blendable. Does not save maps or change wildlife.
 */
UCLASS()
class CRABOUTLINE_API UCrabOutlineSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;
	virtual bool IsTickableInEditor() const override { return false; }

private:
	void Apply();
	void Restore();
	void ApplyCustomDepthMode();
	void RestoreCustomDepthMode();
	void TagCrabMeshes(bool bEnable);
	bool IsCrabMesh(const UInstancedStaticMeshComponent* Component) const;
	void EnsureVolume();
	void DestroyVolume();

	UPROPERTY(Transient) TObjectPtr<APostProcessVolume> Volume;
	UPROPERTY(Transient) TObjectPtr<UMaterialInterface> OutlineMaterial;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> OutlineMid;

	int32 AppliedMode = 0;
	int32 PreviousCustomDepth = INDEX_NONE;
	bool bCustomDepthApplied = false;
	bool bLoggedMissingMaterial = false;
};
