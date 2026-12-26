#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "HybridBuoyantActor.generated.h"

class UBuoyancyComponent;
class UStaticMeshComponent;

UENUM(BlueprintType)
enum class EHybridFloatKind : uint8
{
    Crate,
    Boat
};

/** Minimal Chaos body that uses native Water buoyancy against the hybrid proxy. */
UCLASS()
class WATERLABHYBRID_API AHybridBuoyantActor : public AActor
{
    GENERATED_BODY()

public:
    AHybridBuoyantActor();
    virtual void PostInitializeComponents() override;
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Float")
    TObjectPtr<UStaticMeshComponent> Hull;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Float")
    TObjectPtr<UStaticMeshComponent> Visual;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Float")
    TObjectPtr<UBuoyancyComponent> Buoyancy;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Float")
    EHybridFloatKind Kind = EHybridFloatKind::Crate;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Float")
    bool bDriveForward = false;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Float")
    float DriveForce = 180000.f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Float")
    TObjectPtr<UStaticMesh> VisualMesh;

    void ConfigureForKind();
};
