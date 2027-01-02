#include "ShoreBirdSubsystem.h"

#include "Animation/AnimSequence.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Materials/MaterialInterface.h"
#include "ShoreBirdManager.h"
#include "ShoreBirdRig.h"

namespace
{
	const TCHAR* MeshPath = TEXT("/Game/IslandStyle/Prototype18/ShoreBird/Meshes/SK_ShoreBird.SK_ShoreBird");
	const TCHAR* MatPath = TEXT("/Game/IslandStyle/Prototype18/ShoreBird/Materials/MI_ShoreBird.MI_ShoreBird");
	const TCHAR* IdlePath = TEXT("/Game/IslandStyle/Prototype18/ShoreBird/Anims/A_Bird_Idle.A_Bird_Idle");
	const TCHAR* HopPath = TEXT("/Game/IslandStyle/Prototype18/ShoreBird/Anims/A_Bird_Hop.A_Bird_Hop");
	const TCHAR* FlyPath = TEXT("/Game/IslandStyle/Prototype18/ShoreBird/Anims/A_Bird_Fly.A_Bird_Fly");
}

bool UShoreBirdSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

void UShoreBirdSubsystem::Deinitialize()
{
	ClearRigs();
	Super::Deinitialize();
}

TStatId UShoreBirdSubsystem::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UShoreBirdSubsystem, STATGROUP_Tickables);
}

bool UShoreBirdSubsystem::IsPrototypeMap() const
{
	const UWorld* World = GetWorld();
	if (!World)
	{
		return false;
	}
	const FString Map = World->GetOutermost() ? World->GetOutermost()->GetName() : World->GetMapName();
	return Map.Contains(TEXT("Prototype18"));
}

void UShoreBirdSubsystem::Tick(float DeltaTime)
{
	if (!IsPrototypeMap())
	{
		return;
	}
	if (!EnsureAssets())
	{
		return;
	}
	SyncRigs(DeltaTime);
}

bool UShoreBirdSubsystem::EnsureAssets()
{
	if (bAssetsReady)
	{
		return true;
	}

	Mesh = LoadObject<USkeletalMesh>(nullptr, MeshPath);
	Material = LoadObject<UMaterialInterface>(nullptr, MatPath);
	IdleAnim = LoadObject<UAnimSequence>(nullptr, IdlePath);
	HopAnim = LoadObject<UAnimSequence>(nullptr, HopPath);
	FlyAnim = LoadObject<UAnimSequence>(nullptr, FlyPath);

	bAssetsReady = Mesh && Material && IdleAnim && HopAnim && FlyAnim;
	if (!bAssetsReady && !bLoggedMissing)
	{
		UE_LOG(LogTemp, Warning, TEXT("ShoreBird: Prototype 18 skeletal mesh, material or clips are missing."));
		bLoggedMissing = true;
	}
	else if (bAssetsReady && !bLoggedMissing)
	{
		UE_LOG(LogTemp, Log, TEXT("ShoreBird: Prototype 18 skeletal followers are ready."));
		bLoggedMissing = true;
	}
	return bAssetsReady;
}

void UShoreBirdSubsystem::SyncRigs(float DeltaTime)
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	AShoreBirdManager* Manager = nullptr;
	for (TActorIterator<AShoreBirdManager> It(World); It; ++It)
	{
		Manager = *It;
		break;
	}
	if (!Manager)
	{
		return;
	}

	const int32 Count = Manager->GetBirdCount();
	while (Rigs.Num() < Count)
	{
		FActorSpawnParameters Spawn;
		Spawn.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		Spawn.ObjectFlags |= RF_Transient;
		AShoreBirdRig* Rig = World->SpawnActor<AShoreBirdRig>(AShoreBirdRig::StaticClass(), FTransform::Identity, Spawn);
		if (!Rig)
		{
			break;
		}
		Rig->Build(Mesh, Material, IdleAnim, HopAnim, FlyAnim);
		Rigs.Add(Rig);
	}

	for (int32 Index = 0; Index < Rigs.Num(); ++Index)
	{
		AShoreBirdRig* Rig = Rigs[Index];
		if (!Rig)
		{
			continue;
		}
		if (Index >= Count)
		{
			Rig->SetActorHiddenInGame(true);
			continue;
		}

		const FBirdInfo Info = Manager->GetBird(Index);
		Rig->SetActorHiddenInGame(false);
		Rig->Follow(DeltaTime, Info.Location, Info.Yaw, Info.Size, Info.Speed, Info.State);
	}
}

void UShoreBirdSubsystem::ClearRigs()
{
	for (AShoreBirdRig* Rig : Rigs)
	{
		if (Rig)
		{
			Rig->Destroy();
		}
	}
	Rigs.Reset();
}
