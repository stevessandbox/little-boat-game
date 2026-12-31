#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "AquaticLifeTypes.generated.h"

class UMaterialInterface;
class UStaticMesh;

/** How a fish swims. Distances in cm, times in seconds, angles in degrees. */
UCLASS(BlueprintType)
class AQUATICLIFE_API UAquaticMovementProfile : public UDataAsset
{
	GENERATED_BODY()
public:
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Speed") float CruiseSpeed = 90.f;
	/** Speed when fleeing or hunting. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Speed") float BurstSpeed = 260.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Speed") float Acceleration = 200.f;
	/** 0 = steady swimming, 1 = alternating dashes and glides. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Speed", meta = (ClampMin = 0, ClampMax = 1)) float BurstAmount = 0.2f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Speed") float BurstPeriod = 5.f;

	/** Degrees per second at cruise speed. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Turning") float TurnRate = 90.f;
	/** How quickly turning eases in and out. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Turning") float TurnResponse = 3.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Turning") float MaxPitch = 22.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Turning") float Bank = 15.f;

	/** 0 = just under the surface, 1 = just above the floor. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Depth", meta = (ClampMin = 0, ClampMax = 1)) float DepthPreference = 0.5f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Depth") float DepthWander = 0.15f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Depth") float FloorClearance = 15.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Depth") float SurfaceClearance = 40.f;

	/** Tail beats per second at cruise speed. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Animation") float TailBeat = 2.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Animation") float TailSwing = 1.f;
};

/** Temperament and reactions. */
UCLASS(BlueprintType)
class AQUATICLIFE_API UAquaticBehaviourProfile : public UDataAsset
{
	GENERATED_BODY()
public:
	/** Chance that the next destination is beside coral, weed or rock. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Temperament", meta = (ClampMin = 0, ClampMax = 1)) float Curiosity = 0.4f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Temperament") FVector2D LingerTime = FVector2D(1.5, 4.0);

	/** Radius in which a moving boat is noticed. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fear") float BoatAwareness = 600.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fear") float PredatorAwareness = 400.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fear") FVector2D ReactionDelay = FVector2D(0.1, 0.6);
	/** Seconds to settle after the threat has gone. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fear") float CalmDownTime = 4.f;
	/** Longest continuous flight before the fish gives up and settles. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fear") float MaxFleeTime = 12.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fear", meta = (ClampMin = 0, ClampMax = 1)) float ShelterChance = 0.5f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fear") float ShelterRange = 700.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hunting") bool bHunts = false;
	/** Species carrying any of these tags may be hunted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hunting", meta = (EditCondition = "bHunts")) TArray<FName> PreyTags;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hunting", meta = (EditCondition = "bHunts")) float HuntRange = 1400.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hunting", meta = (EditCondition = "bHunts")) FVector2D HuntInterval = FVector2D(70, 140);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hunting", meta = (EditCondition = "bHunts")) float HuntPatience = 9.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hunting", meta = (EditCondition = "bHunts", ClampMin = 0, ClampMax = 1)) float CatchChance = 0.6f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hunting", meta = (EditCondition = "bHunts")) float FeedDuration = 1.6f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Schooling") bool bSchools = false;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Schooling", meta = (EditCondition = "bSchools")) float Spacing = 40.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Schooling", meta = (EditCondition = "bSchools", ClampMin = 1, ClampMax = 6)) int32 Subgroups = 3;
	/** Multiplier on spacing when tightened and spread out. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Schooling", meta = (EditCondition = "bSchools")) FVector2D SpreadRange = FVector2D(0.7, 1.5);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Schooling", meta = (EditCondition = "bSchools")) FVector2D SplitInterval = FVector2D(14, 30);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Schooling", meta = (EditCondition = "bSchools")) FVector2D SplitDuration = FVector2D(5, 9);
};

/** Where a fish prefers to live. */
UCLASS(BlueprintType)
class AQUATICLIFE_API UAquaticHabitatDefinition : public UDataAsset
{
	GENERATED_BODY()
public:
	/** Preferred water depth range. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Habitat") FVector2D DepthRange = FVector2D(150, 800);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Habitat") float CoralAffinity = 0.5f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Habitat") float WeedAffinity = 0.5f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Habitat") float RockAffinity = 0.5f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Habitat") float OpenAffinity = 0.5f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Habitat") float DefaultRadius = 800.f;
};

/** Appearance of one species and its default profiles. */
UCLASS(BlueprintType)
class AQUATICLIFE_API UAquaticSpecies : public UDataAsset
{
	GENERATED_BODY()
public:
	/** Authored 100 cm long, nose toward +X. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Appearance") TObjectPtr<UStaticMesh> Mesh;
	/** Colour variants. One is picked per fish or per school. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Appearance") TArray<TObjectPtr<UMaterialInterface>> Variants;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Appearance") float Length = 60.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Appearance") float SizeVariation = 0.1f;
	/** Body half height as a fraction of length, used for clearance. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Appearance") float HalfHeight = 0.2f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Appearance") bool bCastShadow = true;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Appearance") float CullDistance = 9000.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Identity") TArray<FName> Tags;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Defaults") TObjectPtr<UAquaticMovementProfile> Movement;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Defaults") TObjectPtr<UAquaticBehaviourProfile> Behaviour;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Defaults") TObjectPtr<UAquaticHabitatDefinition> Habitat;
};

UENUM(BlueprintType)
enum class EAquaticFeatureType : uint8 { Coral, Weed, Rock };

/** Something fish visit or hide beside. */
USTRUCT(BlueprintType)
struct FAquaticFeature
{
	GENERATED_BODY()
	/** Centre of the feature; Z is its top. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Feature") FVector Location = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Feature") float Radius = 100.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Feature") EAquaticFeatureType Type = EAquaticFeatureType::Coral;
};

/** Baked description of one body of water. Grid rows run along +Y. */
UCLASS(BlueprintType)
class AQUATICLIFE_API UAquaticEnvironment : public UDataAsset
{
	GENERATED_BODY()
public:
	/** World XY of the centre of cell (0, 0). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grid") FVector2D Origin = FVector2D::ZeroVector;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grid") float CellSize = 50.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grid") int32 SizeX = 0;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grid") int32 SizeY = 0;
	/** Fallback surface height when no native water body is found. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grid") float WaterLevel = 0.f;
	/** Top of solid terrain and rock. */
	UPROPERTY() TArray<float> Floor;
	/** Top of hard cover such as coral. Never below Floor. */
	UPROPERTY() TArray<float> Cover;
	UPROPERTY() TArray<uint8> Coral;
	UPROPERTY() TArray<uint8> Weed;
	UPROPERTY() TArray<uint8> Rock;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grid") TArray<FAquaticFeature> Features;

	UFUNCTION(BlueprintCallable, Category = "Aquatic Life")
	bool SetGrid(FVector2D InOrigin, float InCellSize, int32 InSizeX, int32 InSizeY, float InWaterLevel,
		const TArray<float>& InFloor, const TArray<float>& InCover, const TArray<uint8>& InCoral,
		const TArray<uint8>& InWeed, const TArray<uint8>& InRock, const TArray<FAquaticFeature>& InFeatures);

	bool IsUsable() const;
};

/** One group in a population. */
USTRUCT(BlueprintType)
struct FAquaticPlacement
{
	GENERATED_BODY()
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Placement") FName Label;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Placement") TObjectPtr<UAquaticSpecies> Species;
	/** World XY. Z is ignored. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Placement") FVector Center = FVector::ZeroVector;
	/** 0 uses the habitat default. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Placement") float Radius = 0.f;
	/** Number of fish. Schooling species form one school of this size. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Placement", meta = (ClampMin = 0)) int32 Count = 1;
	/** -1 picks at random. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Placement") int32 Variant = -1;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Overrides") TObjectPtr<UAquaticMovementProfile> Movement;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Overrides") TObjectPtr<UAquaticBehaviourProfile> Behaviour;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Overrides") TObjectPtr<UAquaticHabitatDefinition> Habitat;
};

/** The wildlife of one island or region. */
UCLASS(BlueprintType)
class AQUATICLIFE_API UAquaticPopulation : public UDataAsset
{
	GENERATED_BODY()
public:
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Population", meta = (TitleProperty = "Label")) TArray<FAquaticPlacement> Placements;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Population") int32 Seed = 1;
	/** Seconds before eaten prey is replaced. 0 disables replacement. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hunting") float RespawnDelay = 45.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hunting") int32 MaxConcurrentHunts = 1;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hunting") float MinTimeBetweenHunts = 60.f;
};
