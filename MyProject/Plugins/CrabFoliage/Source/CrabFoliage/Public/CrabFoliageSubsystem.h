#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "CrabFoliageSubsystem.generated.h"

class ALandWildlifeManager;
class UMaterialInterface;
class UMaterialParameterCollection;
class UStaticMeshComponent;

/**
 * Isolated Prototype 17 runtime. Pushes nearby crab positions into a material
 * parameter collection so grass, plants and bushes bend and then settle.
 * Does not save maps or disable vegetation collision.
 */
UCLASS()
class CRABFOLIAGE_API UCrabFoliageSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;
	virtual bool IsTickableInEditor() const override { return false; }

	UFUNCTION(BlueprintPure, Category = "Crab Foliage")
	float GetInteractionMs() const { return InteractionMs; }

	UFUNCTION(BlueprintPure, Category = "Crab Foliage")
	int32 GetActiveDisturbances() const { return ActiveDisturbances; }

private:
	struct FDisturbance
	{
		FVector Pos = FVector::ZeroVector;
		float Strength = 0.f;
		float Radius = 95.f;
		float Move = 0.f;
	};

	bool IsPrototypeMap() const;
	bool EnsureAssets();
	void ApplyMaterials();
	void RestoreMaterials();
	void UpdateDisturbances(float DeltaTime);
	void WriteCollection();
	bool IsSoftMesh(const UStaticMeshComponent* Component) const;
	UMaterialInterface* ReactionMaterial(UMaterialInterface* Source) const;

	UPROPERTY(Transient) TObjectPtr<UMaterialParameterCollection> Collection;
	UPROPERTY(Transient) TObjectPtr<UMaterialInterface> GrassMeadow;
	UPROPERTY(Transient) TObjectPtr<UMaterialInterface> GrassTall;
	UPROPERTY(Transient) TObjectPtr<UMaterialInterface> GrassShade;
	UPROPERTY(Transient) TObjectPtr<UMaterialInterface> GrassDune;
	UPROPERTY(Transient) TObjectPtr<UMaterialInterface> GrassWetland;
	UPROPERTY(Transient) TObjectPtr<UMaterialInterface> PlantMaterial;
	UPROPERTY(Transient) TObjectPtr<UMaterialInterface> BushMaterial;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Swapped;
	UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInterface>> Original;

	TArray<FDisturbance> Disturbances;
	float InteractionMs = 0.f;
	float LogClock = 0.f;
	int32 ActiveDisturbances = 0;
	bool bAssetsReady = false;
	bool bLoggedMissing = false;
	bool bApplied = false;
};
