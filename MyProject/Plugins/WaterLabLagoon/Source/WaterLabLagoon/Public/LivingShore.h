#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "LivingShore.generated.h"

class ALagoonSurface;
class UMaterialInstanceDynamic;
class UMaterialInterface;
class UStaticMeshComponent;

/** Publishes the lagoon wave state onto shoreline materials. Does not own the clock. */
UCLASS()
class WATERLABLAGOON_API ALivingShore : public AActor
{
    GENERATED_BODY()

public:
    ALivingShore();
    virtual void OnConstruction(const FTransform& Transform) override;
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    virtual bool ShouldTickIfViewportsOnly() const override { return true; }

    UPROPERTY(EditInstanceOnly, BlueprintReadOnly, Category="Shore")
    TObjectPtr<ALagoonSurface> Water;

    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Shore")
    TObjectPtr<UMaterialInterface> ShoreMaterial;

    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Shore")
    TObjectPtr<UMaterialInterface> RockMaterial;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Shore")
    bool bShowWaterline = false;

    UPROPERTY(VisibleInstanceOnly, Transient, Category="Shore")
    int32 BoundMeshes = 0;

private:
    friend struct FShoreRun;
    friend struct FTerrainRun;
    void BindMaterials();
    void Publish();
    void DrawWaterline() const;

    UPROPERTY(Transient, DuplicateTransient)
    TArray<TObjectPtr<UMaterialInstanceDynamic>> ShoreMIDs;

    TSharedPtr<struct FShoreRun> Run;
    TSharedPtr<struct FTerrainRun> TerrainRun;
};
