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

    /** 0 keeps full Gerstner height. Values above 0 fade vertical displacement as rest depth goes to 0. */
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Waves", meta=(ClampMin="0", ClampMax="1"))
    float VerticalShoal = 0.f;

    /** 0 keeps full horizontal Gerstner displacement. Values above 0 fade it as rest depth goes to 0. */
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Waves", meta=(ClampMin="0", ClampMax="1"))
    float HorizontalShoal = 0.f;

    /** Rest-water depth, in cm, at which shoaling reaches full offshore amplitude. */
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Waves", meta=(ClampMin="1"))
    float ShoalDepthCm = 100.f;

    /** Row-major rest terrain Z in cm, covering the 100 m patch. Empty keeps the original unattenuated solve. */
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Waves")
    TArray<float> RestHeightCm;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Waves", meta=(ClampMin="0"))
    int32 RestHeightN = 0;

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

    /** Rest terrain Z in local cm. Returns 0 when no height grid is assigned. */
    float SampleRestHeightCm(FVector2D LocalXYCm) const;

    void ShoalFactors(FVector2D LocalXYCm, float& OutVertical, float& OutHorizontal) const;

private:
    friend struct FLagoonRun;
    void Publish();
    void DrawProbes() const;

    UPROPERTY(Transient, DuplicateTransient)
    TObjectPtr<UMaterialInstanceDynamic> WaterMID;

    bool bShoalDumped = false;

    FLinearColor Packed[4] = {};
    float Omega[4] = {};
    float Harmonic = 0;
    TSharedPtr<struct FLagoonRun> Run;
};
