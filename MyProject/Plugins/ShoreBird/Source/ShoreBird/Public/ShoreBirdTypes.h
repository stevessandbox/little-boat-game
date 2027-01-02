#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "ShoreBirdTypes.generated.h"

class UAnimSequence;
class UMaterialInterface;
class USkeletalMesh;

UENUM(BlueprintType)
enum class EBirdState : uint8
{
	Perch,
	GroundIdle,
	Hop,
	Alert,
	Takeoff,
	Fly,
	Land,
	Settle
};

/** One stylised shore bird. Distances in cm, times in seconds. */
UCLASS(BlueprintType)
class SHOREBIRD_API UBirdSpecies : public UDataAsset
{
	GENERATED_BODY()
public:
	/** Authored about 22 cm tall, beak toward +X, feet on Z = 0. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Appearance") TObjectPtr<USkeletalMesh> Mesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Appearance") TObjectPtr<UMaterialInterface> Material;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Appearance") TObjectPtr<UAnimSequence> IdleAnim;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Appearance") TObjectPtr<UAnimSequence> HopAnim;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Appearance") TObjectPtr<UAnimSequence> FlyAnim;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Appearance") TObjectPtr<UAnimSequence> TakeoffAnim;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Appearance") TObjectPtr<UAnimSequence> LandAnim;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Appearance") float Size = 22.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Appearance") float SizeVariation = 0.08f;
};

USTRUCT(BlueprintType)
struct FBirdPlacement
{
	GENERATED_BODY()
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Placement") FName Label;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Placement") FVector Center = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Placement") float Radius = 420.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Placement", meta = (ClampMin = 0)) int32 Count = 1;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Placement") bool bPreferPerch = true;
};

UCLASS(BlueprintType)
class SHOREBIRD_API UBirdPopulation : public UDataAsset
{
	GENERATED_BODY()
public:
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Population") TObjectPtr<UBirdSpecies> Species;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Population", meta = (TitleProperty = "Label")) TArray<FBirdPlacement> Placements;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Population") int32 Seed = 18;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Population") int32 MaxBirds = 8;
};

USTRUCT(BlueprintType)
struct FBirdPerch
{
	GENERATED_BODY()
	UPROPERTY(BlueprintReadOnly, Category = "Shore Bird") FName Label;
	UPROPERTY(BlueprintReadOnly, Category = "Shore Bird") FVector Location = FVector::ZeroVector;
	UPROPERTY(BlueprintReadOnly, Category = "Shore Bird") float Radius = 28.f;
	UPROPERTY(BlueprintReadOnly, Category = "Shore Bird") float Score = 0.f;
};
