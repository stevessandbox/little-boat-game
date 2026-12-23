#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "FloatingBoat.generated.h"

/** Simple assembly for the lab. The hull art is a child, not the source of buoyancy. */
UCLASS()
class WATERLABLAGOON_API AFloatingBoat : public AActor
{
    GENERATED_BODY()

public:
    AFloatingBoat();
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Boat")
    TObjectPtr<UStaticMeshComponent> Visual;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Boat")
    TObjectPtr<class UMooredBuoyancyComponent> Buoyancy;

private:
    TSharedPtr<struct FBoatRun> Run;
};
