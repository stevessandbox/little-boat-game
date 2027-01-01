#include "CrabFoliageSubsystem.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Kismet/KismetMaterialLibrary.h"
#include "LandWildlifeManager.h"
#include "Materials/MaterialInterface.h"
#include "Materials/MaterialParameterCollection.h"

namespace
{
	const TCHAR* CollectionPath = TEXT("/Game/IslandStyle/Prototype17/Foliage/MPC_CrabFoliage17.MPC_CrabFoliage17");
	const TCHAR* PlantPath = TEXT("/Game/IslandStyle/Prototype17/Foliage/Materials/MI_GroundPlant17.MI_GroundPlant17");
	const TCHAR* BushPath = TEXT("/Game/IslandStyle/Prototype17/Foliage/Materials/MI_Foliage17.MI_Foliage17");
	constexpr int32 MaxDisturbances = 12;
	constexpr float RecoverSeconds = 1.35f;
}

bool UCrabFoliageSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

void UCrabFoliageSubsystem::Deinitialize()
{
	RestoreMaterials();
	Super::Deinitialize();
}

TStatId UCrabFoliageSubsystem::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UCrabFoliageSubsystem, STATGROUP_Tickables);
}

bool UCrabFoliageSubsystem::IsPrototypeMap() const
{
	const UWorld* World = GetWorld();
	if (!World)
	{
		return false;
	}
	const FString Map = World->GetOutermost() ? World->GetOutermost()->GetName() : World->GetMapName();
	return Map.Contains(TEXT("Prototype17"));
}

void UCrabFoliageSubsystem::Tick(float DeltaTime)
{
	if (!IsPrototypeMap())
	{
		return;
	}
	if (!EnsureAssets())
	{
		return;
	}
	const double T0 = FPlatformTime::Seconds();
	ApplyMaterials();
	UpdateDisturbances(DeltaTime);
	WriteCollection();
	InteractionMs = FMath::Lerp(InteractionMs, float((FPlatformTime::Seconds() - T0) * 1000.0), 0.08f);
	LogClock += DeltaTime;
	if (LogClock >= 2.f)
	{
		LogClock = 0.f;
		UE_LOG(LogTemp, Log, TEXT("CrabFoliage: interaction %.3f ms, disturbances %d"), InteractionMs, ActiveDisturbances);
	}
}

bool UCrabFoliageSubsystem::EnsureAssets()
{
	if (bAssetsReady)
	{
		return true;
	}
	Collection = LoadObject<UMaterialParameterCollection>(nullptr, CollectionPath);
	GrassMeadow = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/IslandStyle/Prototype17/Foliage/Materials/MI_Grass17_Meadow.MI_Grass17_Meadow"));
	GrassTall = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/IslandStyle/Prototype17/Foliage/Materials/MI_Grass17_Tall.MI_Grass17_Tall"));
	GrassShade = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/IslandStyle/Prototype17/Foliage/Materials/MI_Grass17_Shade.MI_Grass17_Shade"));
	GrassDune = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/IslandStyle/Prototype17/Foliage/Materials/MI_Grass17_Dune.MI_Grass17_Dune"));
	GrassWetland = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/IslandStyle/Prototype17/Foliage/Materials/MI_Grass17_Wetland.MI_Grass17_Wetland"));
	PlantMaterial = LoadObject<UMaterialInterface>(nullptr, PlantPath);
	BushMaterial = LoadObject<UMaterialInterface>(nullptr, BushPath);
	bAssetsReady = Collection && GrassMeadow && GrassTall && GrassShade && GrassDune && GrassWetland && PlantMaterial && BushMaterial;
	if (!bAssetsReady && !bLoggedMissing)
	{
		UE_LOG(LogTemp, Warning, TEXT("CrabFoliage: Prototype 17 interaction materials are missing."));
		bLoggedMissing = true;
	}
	else if (bAssetsReady && !bLoggedMissing)
	{
		UE_LOG(LogTemp, Log, TEXT("CrabFoliage: Prototype 17 foliage reaction is ready."));
		bLoggedMissing = true;
	}
	return bAssetsReady;
}

bool UCrabFoliageSubsystem::IsSoftMesh(const UStaticMeshComponent* Component) const
{
	if (!Component || !Component->GetStaticMesh())
	{
		return false;
	}
	const FString Name = Component->GetStaticMesh()->GetName();
	if (Name.Contains(TEXT("Tree")) || Name.Contains(TEXT("Palm")) || Name.Contains(TEXT("Rock")))
	{
		return false;
	}
	return Name.Contains(TEXT("Grass")) || Name.Contains(TEXT("Plant")) || Name.Contains(TEXT("Flower"))
		|| Name.Contains(TEXT("Fern")) || Name.Contains(TEXT("Bush")) || Name.Contains(TEXT("Broadleaf"))
		|| Name.Contains(TEXT("Banana")) || Name.Contains(TEXT("Reed")) || Name.Contains(TEXT("Vine"))
		|| Name.Contains(TEXT("Hibiscus")) || Name.Contains(TEXT("Creeper"));
}

UMaterialInterface* UCrabFoliageSubsystem::ReactionMaterial(UMaterialInterface* Source) const
{
	if (!Source)
	{
		return nullptr;
	}
	const FString Name = Source->GetName();
	if (Name.Contains(TEXT("Dune")))
	{
		return GrassDune;
	}
	if (Name.Contains(TEXT("Tall")))
	{
		return GrassTall;
	}
	if (Name.Contains(TEXT("Shade")))
	{
		return GrassShade;
	}
	if (Name.Contains(TEXT("Wetland")))
	{
		return GrassWetland;
	}
	if (Name.Contains(TEXT("Grass")))
	{
		return GrassMeadow;
	}
	if (Name.Contains(TEXT("Plant")) || Name.Contains(TEXT("GroundPlant")))
	{
		return PlantMaterial;
	}
	if (Name.Contains(TEXT("Foliage")))
	{
		return BushMaterial;
	}
	return nullptr;
}

void UCrabFoliageSubsystem::ApplyMaterials()
{
	if (bApplied)
	{
		return;
	}
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}
	for (TActorIterator<AActor> It(World); It; ++It)
	{
		TArray<UStaticMeshComponent*> Meshes;
		It->GetComponents<UStaticMeshComponent>(Meshes);
		for (UStaticMeshComponent* Component : Meshes)
		{
			if (!IsSoftMesh(Component))
			{
				continue;
			}
			UMaterialInterface* Current = Component->GetMaterial(0);
			UMaterialInterface* Replacement = ReactionMaterial(Current);
			if (!Replacement)
			{
				continue;
			}
			Swapped.Add(Component);
			Original.Add(Current);
			Component->SetMaterial(0, Replacement);
			Component->SetEvaluateWorldPositionOffset(true);
		}
	}
	bApplied = true;
}

void UCrabFoliageSubsystem::RestoreMaterials()
{
	for (int32 i = 0; i < Swapped.Num(); ++i)
	{
		if (Swapped[i] && Original.IsValidIndex(i))
		{
			Swapped[i]->SetMaterial(0, Original[i]);
		}
	}
	Swapped.Reset();
	Original.Reset();
	bApplied = false;
}

void UCrabFoliageSubsystem::UpdateDisturbances(float DeltaTime)
{
	for (int32 i = Disturbances.Num() - 1; i >= 0; --i)
	{
		Disturbances[i].Strength -= DeltaTime / RecoverSeconds;
		Disturbances[i].Move = FMath::FInterpTo(Disturbances[i].Move, 0.f, DeltaTime, 6.f);
		if (Disturbances[i].Strength <= 0.02f)
		{
			Disturbances.RemoveAt(i);
		}
	}

	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}
	for (TActorIterator<ALandWildlifeManager> It(World); It; ++It)
	{
		const int32 Count = It->GetAnimalCount();
		for (int32 i = 0; i < Count; ++i)
		{
			const FLandAnimalInfo Info = It->GetAnimal(i);
			int32 Best = INDEX_NONE;
			float BestD = 48.f;
			for (int32 d = 0; d < Disturbances.Num(); ++d)
			{
				const float Dist = FVector::Dist2D(Disturbances[d].Pos, Info.Location);
				if (Dist < BestD)
				{
					BestD = Dist;
					Best = d;
				}
			}
			if (Best == INDEX_NONE)
			{
				if (Disturbances.Num() >= MaxDisturbances)
				{
					int32 Weakest = 0;
					for (int32 d = 1; d < Disturbances.Num(); ++d)
					{
						if (Disturbances[d].Strength < Disturbances[Weakest].Strength)
						{
							Weakest = d;
						}
					}
					Best = Weakest;
				}
				else
				{
					Best = Disturbances.AddDefaulted();
				}
			}
			Disturbances[Best].Pos = Info.Location;
			Disturbances[Best].Strength = 1.f;
			Disturbances[Best].Radius = Info.bSheltering ? 70.f : 95.f;
			Disturbances[Best].Move = FMath::FInterpTo(Disturbances[Best].Move, Info.Speed, DeltaTime, 8.f);
		}
	}
	ActiveDisturbances = Disturbances.Num();
}

void UCrabFoliageSubsystem::WriteCollection()
{
	UWorld* World = GetWorld();
	if (!World || !Collection)
	{
		return;
	}
	for (int32 i = 0; i < MaxDisturbances; ++i)
	{
		FLinearColor Value(0.f, 0.f, 0.f, 0.f);
		if (Disturbances.IsValidIndex(i))
		{
			Value = FLinearColor(Disturbances[i].Pos.X, Disturbances[i].Pos.Y, Disturbances[i].Pos.Z, Disturbances[i].Strength);
		}
		UKismetMaterialLibrary::SetVectorParameterValue(World, Collection, *FString::Printf(TEXT("Crab%d"), i), Value);
		const float Move = Disturbances.IsValidIndex(i) ? Disturbances[i].Move : 0.f;
		UKismetMaterialLibrary::SetScalarParameterValue(World, Collection, *FString::Printf(TEXT("CrabMove%d"), i), Move);
	}
	UKismetMaterialLibrary::SetScalarParameterValue(World, Collection, TEXT("Bend"), 16.f);
	UKismetMaterialLibrary::SetScalarParameterValue(World, Collection, TEXT("Radius"), 95.f);
}
