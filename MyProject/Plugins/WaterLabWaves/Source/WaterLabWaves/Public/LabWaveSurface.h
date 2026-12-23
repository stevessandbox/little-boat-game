#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "LabWaveSurface.generated.h"

USTRUCT(BlueprintType)
struct WATERLABWAVES_API FLabWave
{
    GENERATED_BODY()

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Wave", meta=(ClampMin="0"))
    float AmplitudeCm = 0;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Wave", meta=(ClampMin="1"))
    float WavelengthM = 10;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Wave", meta=(ClampMin="0.2"))
    float PeriodSeconds = 3;

    /** From local +X toward +Y. */
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Wave")
    float DirectionDegrees = 0;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Wave")
    float PhaseDegrees = 0;
};

/** Copyable preset; four fixed slots match the material's four vector inputs. */
USTRUCT(BlueprintType)
struct WATERLABWAVES_API FLabWaveProfile
{
    GENERATED_BODY()

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Profile")
    FLabWave Swell = {11.f, 18.f, 3.4f, 12.f, 0.f};

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Profile")
    FLabWave Secondary = {6.f, 11.f, 2.65f, -32.f, 73.f};

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Profile")
    FLabWave CrossWave = {3.5f, 6.5f, 2.04f, 68.f, 157.f};

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Profile")
    FLabWave Chop = {1.8f, 3.8f, 1.56f, -58.f, 241.f};
};

USTRUCT(BlueprintType)
struct WATERLABWAVES_API FLabSurfaceSample
{
    GENERATED_BODY()

    UPROPERTY(BlueprintReadOnly, Category="Water")
    double HeightCm = 0;

    UPROPERTY(BlueprintReadOnly, Category="Water")
    FVector Normal = FVector::UpVector;

    UPROPERTY(BlueprintReadOnly, Category="Water")
    float VerticalSpeedCmPerSec = 0;
};

/** Horizontal 100 m patch. UV0 goes from local (-5000,-5000) to (+5000,+5000) cm. */
UCLASS()
class WATERLABWAVES_API ALabWaveSurface : public AActor
{
    GENERATED_BODY()

public:
    ALabWaveSurface();
    virtual void Tick(float DeltaSeconds) override;
    virtual void BeginPlay() override;
    virtual void OnConstruction(const FTransform& Transform) override;
    virtual bool ShouldTickIfViewportsOnly() const override { return true; }

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Water")
    TObjectPtr<UStaticMeshComponent> Surface;

    UPROPERTY(EditAnywhere, Category="Water")
    TObjectPtr<UStaticMesh> FineGrid;

    UPROPERTY(EditAnywhere, Category="Water")
    TObjectPtr<UStaticMesh> CoarseGrid;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Water")
    bool bUse50cmGrid = false;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Waves")
    FLabWaveProfile Profile;

    /** Physical amplitude only. Fine ripples remain live at zero amplitude. */
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Waves", meta=(ClampMin="0"))
    float AmplitudeScale = 1.f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Waves")
    bool bFreeze = false;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Waves")
    bool bShowProbes = false;

    UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Transient, Category="Waves")
    double SimulationSeconds = 0;

    /** World coordinates in cm. Returns false outside the patch or before publication. */
    UFUNCTION(BlueprintPure, Category="Water")
    bool SampleWaterSurface(FVector WorldLocation, FLabSurfaceSample& Sample) const;

private:
    void Publish();
    void DrawProbes() const;

    UPROPERTY(Transient, DuplicateTransient)
    TObjectPtr<UMaterialInstanceDynamic> WaterMID;

    FLinearColor Packed[4] = {};
    float Omega[4] = {};
    TSharedPtr<struct FLabRun> Run;
};
