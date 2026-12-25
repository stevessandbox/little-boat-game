#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "BeachSwash.generated.h"

class ALagoonSurface;
class UMaterialInstanceDynamic;
class UMaterialInterface;
class UTexture2D;

/**
 * Isolated beach-swash representation. Tracks a moving front from the
 * incoming lagoon waves and writes wetness. Not a fluid solver and not
 * a second wave clock.
 */
UCLASS()
class WATERLABLAGOON_API ABeachSwash : public AActor
{
    GENERATED_BODY()

public:
    ABeachSwash();
    virtual void BeginDestroy() override;
    virtual void OnConstruction(const FTransform& Transform) override;
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    virtual bool ShouldTickIfViewportsOnly() const override { return true; }

    UPROPERTY(EditInstanceOnly, BlueprintReadOnly, Category="Swash")
    TObjectPtr<ALagoonSurface> Water;

    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Swash")
    TObjectPtr<UMaterialInterface> SheetMaterial;

    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Swash")
    TObjectPtr<UMaterialInterface> SandMaterial;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Swash")
    float SheetAmount = 1.f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Swash")
    float WetAmount = 1.f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Swash")
    float RunupMetres = 0.85f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Swash")
    float AdvanceMetresPerSec = 2.8f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Swash")
    float DrainMetresPerSec = 1.35f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Swash")
    float DryTauSeconds = 3.2f;

    UPROPERTY(VisibleInstanceOnly, Transient, Category="Swash")
    int32 BoundMeshes = 0;

    UPROPERTY(VisibleInstanceOnly, Transient, Category="Swash")
    float SwashUpdateMs = 0.f;

    UFUNCTION(BlueprintCallable, Category="Swash")
    void ResetSwash();

    UFUNCTION(BlueprintCallable, Category="Swash")
    void StepSwash(float DeltaSeconds);

private:
    void BindMaterials();
    void EnsureResources();
    void PackWaves();
    void PublishMaterials();
    void Integrate(float DeltaSeconds);
    void UploadState();
    bool Solve(float WorldXCm, float WorldYCm, float& OutHeightCm, float& OutSpeed) const;
    float TerrainHeightCm(float XM, float YM) const;
    float FirstCrossingM(float YM, float HintM) const;
    void Smooth(TArray<float>& Values, int32 Radius) const;

    UPROPERTY(Transient, DuplicateTransient)
    TObjectPtr<UMaterialInstanceDynamic> SheetMID;

    UPROPERTY(Transient, DuplicateTransient)
    TObjectPtr<UMaterialInstanceDynamic> SandMID;

    UPROPERTY(Transient, DuplicateTransient)
    TObjectPtr<UTexture2D> StateTexture;

    FLinearColor Packed[4] = {};
    float Omega[4] = {};
    float Harmonic = 0.f;
    float Ratio = 0.f;
    FVector Origin = FVector::ZeroVector;
    float Yaw = 0.f;

    int32 Width = 0;
    int32 Height = 0;
    TArray<float> LineM;
    TArray<float> FrontM;
    TArray<float> Wetness;
    float LeadM = 0.f;
    TArray<FFloat16Color> Pixels;
    bool bHasState = false;
    bool bTextureRooted = false;
};
