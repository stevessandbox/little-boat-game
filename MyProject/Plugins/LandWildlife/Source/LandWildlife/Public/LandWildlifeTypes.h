#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "LandWildlifeTypes.generated.h"

class UMaterialInterface;
class UStaticMesh;

/** Ground movement. Distances in cm, times in seconds, angles in degrees. */
UCLASS(BlueprintType)
class LANDWILDLIFE_API ULandMovementProfile : public UDataAsset
{
	GENERATED_BODY()
public:
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Speed") float WalkSpeed = 55.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Speed") float BurstSpeed = 140.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Speed") float Acceleration = 220.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Turning") float TurnRate = 220.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gait") float StepRate = 7.5f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gait") float BodyBob = 1.4f;
};

/** Temperament and reactions. */
UCLASS(BlueprintType)
class LANDWILDLIFE_API ULandBehaviourProfile : public UDataAsset
{
	GENERATED_BODY()
public:
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wander") FVector2D BurstTime = FVector2D(0.7, 1.8);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wander") FVector2D PauseTime = FVector2D(0.8, 2.4);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wander", meta = (ClampMin = 0, ClampMax = 1)) float ForageChance = 0.28f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wander") FVector2D ForageTime = FVector2D(1.4, 3.2);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fear") float Awareness = 700.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fear") FVector2D ReactionDelay = FVector2D(0.12, 0.55);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fear") float CalmDownTime = 3.4f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fear") float MaxRetreatTime = 10.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fear", meta = (ClampMin = 0, ClampMax = 1)) float ShelterChance = 0.82f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fear") float ShelterRange = 900.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fear") FVector2D ShelterHold = FVector2D(1.6, 3.4);
};

/** Where a land animal prefers to live. */
UCLASS(BlueprintType)
class LANDWILDLIFE_API ULandHabitatDefinition : public UDataAsset
{
	GENERATED_BODY()
public:
	/** Height above water, in cm. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Habitat") FVector2D HeightRange = FVector2D(8, 280);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Habitat") float MaxSlopeDegrees = 28.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Habitat") float ShoreAffinity = 0.7f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Habitat") float RockAffinity = 0.55f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Habitat") float DefaultRadius = 600.f;
};

UCLASS(BlueprintType)
class LANDWILDLIFE_API ULandSpecies : public UDataAsset
{
	GENERATED_BODY()
public:
	/** Authored 32 cm wide, eyes toward +X, feet on Z = 0. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Appearance") TObjectPtr<UStaticMesh> Mesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Appearance") TArray<TObjectPtr<UMaterialInterface>> Variants;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Appearance") float Size = 32.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Appearance") float SizeVariation = 0.12f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Appearance") bool bCastShadow = true;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Appearance") float CullDistance = 7000.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Defaults") TObjectPtr<ULandMovementProfile> Movement;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Defaults") TObjectPtr<ULandBehaviourProfile> Behaviour;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Defaults") TObjectPtr<ULandHabitatDefinition> Habitat;
};

USTRUCT(BlueprintType)
struct FLandShelter
{
	GENERATED_BODY()
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Shelter") FName Label;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Shelter") FVector Location = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Shelter") float Radius = 80.f;
};

USTRUCT(BlueprintType)
struct FLandPlacement
{
	GENERATED_BODY()
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Placement") FName Label;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Placement") TObjectPtr<ULandSpecies> Species;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Placement") FVector Center = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Placement") float Radius = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Placement", meta = (ClampMin = 0)) int32 Count = 1;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Placement") int32 Variant = -1;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Overrides") TObjectPtr<ULandMovementProfile> Movement;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Overrides") TObjectPtr<ULandBehaviourProfile> Behaviour;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Overrides") TObjectPtr<ULandHabitatDefinition> Habitat;
};

UCLASS(BlueprintType)
class LANDWILDLIFE_API ULandPopulation : public UDataAsset
{
	GENERATED_BODY()
public:
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Population", meta = (TitleProperty = "Label")) TArray<FLandPlacement> Placements;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Population") int32 Seed = 1;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Population") int32 MaxAnimals = 48;
};
