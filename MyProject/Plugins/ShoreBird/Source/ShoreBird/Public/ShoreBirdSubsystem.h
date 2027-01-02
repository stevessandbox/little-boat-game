#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "ShoreBirdSubsystem.generated.h"

class AShoreBirdManager;
class AShoreBirdRig;
class UAnimSequence;
class UMaterialInterface;
class USkeletalMesh;

/**
 * Isolated Prototype 18 runtime. Draws skeletal shore birds that follow
 * AShoreBirdManager. Ticks only on the Prototype 18 lab.
 */
UCLASS()
class SHOREBIRD_API UShoreBirdSubsystem : public UTickableWorldSubsystem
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
	void SyncRigs(float DeltaTime);
	void ClearRigs();

	UPROPERTY(Transient) TObjectPtr<USkeletalMesh> Mesh;
	UPROPERTY(Transient) TObjectPtr<UMaterialInterface> Material;
	UPROPERTY(Transient) TObjectPtr<UAnimSequence> IdleAnim;
	UPROPERTY(Transient) TObjectPtr<UAnimSequence> HopAnim;
	UPROPERTY(Transient) TObjectPtr<UAnimSequence> FlyAnim;
	UPROPERTY(Transient) TArray<TObjectPtr<AShoreBirdRig>> Rigs;

	bool bAssetsReady = false;
	bool bLoggedMissing = false;
};
