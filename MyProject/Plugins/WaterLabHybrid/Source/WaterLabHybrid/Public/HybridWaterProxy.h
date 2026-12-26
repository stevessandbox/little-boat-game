#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "HybridWaterProxy.generated.h"

class ALagoonSurface;
class AWaterBodyCustom;
class UBoxComponent;
class ULagoonWaterWaves;
class UStaticMesh;

/** Hidden native Water Body used only as a query and buoyancy proxy. */
UCLASS()
class WATERLABHYBRID_API AHybridWaterProxy : public AActor
{
    GENERATED_BODY()

public:
    AHybridWaterProxy();
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    virtual bool ShouldTickIfViewportsOnly() const override { return true; }

    UPROPERTY(EditAnywhere, Category="Water")
    TObjectPtr<ALagoonSurface> Lagoon;

    UPROPERTY(VisibleAnywhere, Category="Water")
    TObjectPtr<AWaterBodyCustom> WaterBody;

    UPROPERTY(VisibleAnywhere, Category="Water")
    TObjectPtr<ULagoonWaterWaves> Waves;

    UPROPERTY(VisibleAnywhere, Category="Water")
    TObjectPtr<UBoxComponent> OverlapVolume;

    UFUNCTION(BlueprintCallable, Category="Water")
    void ConfigureProxy();

    UFUNCTION(BlueprintPure, Category="Water")
    bool QueryNativeSurface(FVector WorldLocation, FVector& OutSurface, FVector& OutNormal, float& OutDepth) const;

    void RegisterOverlappingBodies();

private:
    void HideNativeRendering();
    UStaticMesh* LoadProxyMesh() const;

    UFUNCTION()
    void OnOverlapBegin(UPrimitiveComponent* OverlappedComponent, AActor* OtherActor,
                        UPrimitiveComponent* OtherComp, int32 OtherBodyIndex, bool bFromSweep,
                        const FHitResult& SweepResult);

    UFUNCTION()
    void OnOverlapEnd(UPrimitiveComponent* OverlappedComponent, AActor* OtherActor,
                      UPrimitiveComponent* OtherComp, int32 OtherBodyIndex);
};
