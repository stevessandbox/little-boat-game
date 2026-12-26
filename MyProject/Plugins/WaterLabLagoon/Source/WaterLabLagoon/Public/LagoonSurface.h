#pragma once

#include "CoreMinimal.h"
#include "LabWaveSurface.h"
#include "LagoonSurface.generated.h"

UENUM(BlueprintType)
enum class ELagoonShape : uint8
{
    Sinusoidal,
    Sharpened,
    Gerstner
};

/** One horizontal, unit-scale 100 m patch. Changing shape never restarts the clock. */
UCLASS()
class WATERLABLAGOON_API ALagoonSurface : public AActor
{
    GENERATED_BODY()

public:
    ALagoonSurface();
    virtual void OnConstruction(const FTransform& Transform) override;
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    virtual bool ShouldTickIfViewportsOnly() const override { return true; }

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Water")
    TObjectPtr<UStaticMeshComponent> Surface;

    UPROPERTY(EditAnywhere, Category="Water")
    TObjectPtr<UStaticMesh> FineGrid;

    UPROPERTY(EditAnywhere, Category="Water")
    TObjectPtr<UStaticMesh> CoarseGrid;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Comparison")
    ELagoonShape Shape = ELagoonShape::Gerstner;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Comparison")
    bool bUseOriginalProfile = false;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Comparison")
    bool bUse50cmGrid = false;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Comparison")
    bool bFreeze = false;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Comparison")
    bool bShowProbes = false;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Transient, Category="Comparison", meta=(ClampMin="0"))
    double SimulationSeconds = 0;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Waves")
    FLabWaveProfile Profile;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Waves", meta=(ClampMin="0"))
    float AmplitudeScale = 1.f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Waves", meta=(ClampMin="0", ClampMax="0.24"))
    float CrestHarmonic = 0.18f;

    /** Ratio of horizontal to vertical amplitude, subject to no-fold and WPO limits. */
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Waves", meta=(ClampMin="0", ClampMax="3"))
    float HorizontalRatio = 1.65f;

    /** 0 keeps the published v07 profile. Values above 0 add slow shared amplitude, wavelength, direction and phase drift. */
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Waves", meta=(ClampMin="0", ClampMax="1"))
    float WaveVariation = 0.f;

    UPROPERTY(VisibleInstanceOnly, Transient, Category="Waves")
    float EffectiveRatio = 0;

    /** World cm. Vertical speed is the derivative at fixed world XY, not particle speed. */
    UFUNCTION(BlueprintPure, Category="Water")
    bool SampleWaterSurface(FVector WorldLocation, FLabSurfaceSample& Sample) const;

    /** Copy the packed GPU wave state. Shore materials must use this, not a second clock. */
    void ApplyPublishedParameters(class UMaterialInstanceDynamic& Dest) const;

    /** Read-only copy of the published Gerstner state. Does not change water or boat queries. */
    void CopyPublishedWaves(FLinearColor OutPacked[4], float OutOmega[4], float& OutHarmonic,
                            float& OutRatio, FVector& OutOrigin, float& OutYaw) const;

private:
    friend struct FLagoonRun;
    void Publish();
    void DrawProbes() const;

    UPROPERTY(Transient, DuplicateTransient)
    TObjectPtr<UMaterialInstanceDynamic> WaterMID;

    FLinearColor Packed[4] = {};
    float Omega[4] = {};
    float Harmonic = 0;
    TSharedPtr<struct FLagoonRun> Run;
};
