#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "MooredBuoyancyComponent.generated.h"

class ALagoonSurface;

/** Station in the level, unrotated waterplane of the hull. X forward, Y starboard. */
USTRUCT(BlueprintType)
struct WATERLABLAGOON_API FHullStation
{
    GENERATED_BODY()

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Hull")
    FVector2D LocalCm = FVector2D::ZeroVector;

    /** Relative supported area. Zero disables this station. */
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Hull", meta=(ClampMin="0"))
    float Weight = 1;
};

USTRUCT(BlueprintType)
struct WATERLABLAGOON_API FFloatResponse
{
    GENERATED_BODY()

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Response", meta=(ClampMin="0.1", ClampMax="4"))
    float FrequencyHz = 1;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Response", meta=(ClampMin="0.2", ClampMax="1.5"))
    float DampingRatio = .9f;
};

/** A three-axis kinematic mooring, not a Chaos force or a renderer. Owns Z, pitch and roll only. */
UCLASS(ClassGroup=(WaterLab), meta=(BlueprintSpawnableComponent))
class WATERLABLAGOON_API UMooredBuoyancyComponent : public UActorComponent
{
    GENERATED_BODY()

public:
    UMooredBuoyancyComponent();
    virtual void BeginPlay() override;
    virtual void TickComponent(float DeltaTime, ELevelTick TickType,
                               FActorComponentTickFunction* ThisTickFunction) override;

    UPROPERTY(EditInstanceOnly, BlueprintReadOnly, Category="Buoyancy")
    TObjectPtr<ALagoonSurface> Water;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Buoyancy")
    TArray<FHullStation> Stations;

    /** Origin height above the fitted waterline. Does not change the wave field. */
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Buoyancy")
    float WaterlineOffsetCm = 0;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Buoyancy")
    FFloatResponse Heave = {1.55f, .86f};

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Buoyancy")
    FFloatResponse Pitch = {1.2f, .92f};

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Buoyancy")
    FFloatResponse Roll = {1.05f, .93f};

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Buoyancy", meta=(ClampMin="0", ClampMax="1"))
    float PitchGain = .96f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Buoyancy", meta=(ClampMin="0", ClampMax="1"))
    float RollGain = .8f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Buoyancy", meta=(ClampMin="0", ClampMax="40"))
    float MaxTiltDegrees = 12;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Buoyancy")
    bool bShowStations = false;

    UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Transient, Category="Buoyancy")
    bool bValidContact = false;

    UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Transient, Category="Buoyancy")
    double TargetHeightCm = 0;

    UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Transient, Category="Buoyancy")
    FRotator TargetRotation = FRotator::ZeroRotator;

private:
    bool FitWaterplane(const FVector& Origin, double Yaw);
    bool bInitialized = false;
    double LastTime = 0;
    // Components are world Z in centimetres, pitch and roll in degrees.
    FVector Pose = FVector::ZeroVector;
    FVector Velocity = FVector::ZeroVector;
    FVector PreviousTarget = FVector::ZeroVector;
};
