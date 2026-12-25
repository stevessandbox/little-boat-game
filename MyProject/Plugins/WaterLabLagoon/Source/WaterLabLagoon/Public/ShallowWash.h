#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "ShallowWash.generated.h"

class ALagoonSurface;
class UMaterialInstanceDynamic;
class UMaterialInterface;
class UStaticMeshComponent;

/** Publishes the lagoon wave state onto a shoreline wash mesh. Does not own the clock. */
UCLASS()
class WATERLABLAGOON_API AShallowWash : public AActor
{
    GENERATED_BODY()

public:
    AShallowWash();
    virtual void OnConstruction(const FTransform& Transform) override;
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    virtual bool ShouldTickIfViewportsOnly() const override { return true; }

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Wash")
    TObjectPtr<UStaticMeshComponent> WashMesh;

    UPROPERTY(EditInstanceOnly, BlueprintReadOnly, Category="Wash")
    TObjectPtr<ALagoonSurface> Water;

    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Wash")
    TObjectPtr<UMaterialInterface> WashMaterial;

    /** Full-shore connectivity mask. v0.6A keeps this on. */
    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Wash")
    bool bEnableConnect = true;

    UPROPERTY(VisibleInstanceOnly, Transient, Category="Wash")
    int32 BoundMeshes = 0;

    UPROPERTY(VisibleInstanceOnly, Transient, Category="Wash")
    float ConnectUpdateMs = 0.f;

private:
    friend struct FWashRun;
    void BindMaterial();
    void Publish();
    void EnableOccluders();
    bool ConnectEnabled() const;

    UPROPERTY(Transient, DuplicateTransient)
    TObjectPtr<UMaterialInstanceDynamic> WashMID;

    TSharedPtr<struct FWashConnect> Connect;
    TSharedPtr<struct FWashRun> Run;
};
