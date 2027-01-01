#include "CrabStrideSubsystem.h"

#include "Animation/AnimSequence.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "LandWildlifeManager.h"
#include "Materials/MaterialInterface.h"
#include "CrabStrideRig.h"

namespace
{
	const TCHAR* MeshPath = TEXT("/Game/IslandStyle/Prototype17/LandWildlife/Meshes/SK_Crab_Beach.SK_Crab_Beach");
	const TCHAR* MatPath = TEXT("/Game/IslandStyle/Prototype17/LandWildlife/Materials/MI_Crab_Stride.MI_Crab_Stride");
	const TCHAR* WalkPath = TEXT("/Game/IslandStyle/Prototype17/LandWildlife/Anims/A_Crab_Walk.A_Crab_Walk");
	const TCHAR* IdlePath = TEXT("/Game/IslandStyle/Prototype17/LandWildlife/Anims/A_Crab_Idle.A_Crab_Idle");
}

bool UCrabStrideSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

void UCrabStrideSubsystem::Deinitialize()
{
	ClearRigs();
	HideSourceCrabs(false);
	Super::Deinitialize();
}

TStatId UCrabStrideSubsystem::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UCrabStrideSubsystem, STATGROUP_Tickables);
}

bool UCrabStrideSubsystem::IsPrototypeMap() const
{
	const UWorld* World = GetWorld();
	if (!World)
	{
		return false;
	}
	const FString Map = World->GetOutermost() ? World->GetOutermost()->GetName() : World->GetMapName();
	return Map.Contains(TEXT("Prototype17"));
}

void UCrabStrideSubsystem::Tick(float DeltaTime)
{
	if (!IsPrototypeMap())
	{
		return;
	}
	if (!EnsureAssets())
	{
		return;
	}
	HideSourceCrabs(true);
	SyncRigs(DeltaTime);
}

bool UCrabStrideSubsystem::EnsureAssets()
{
	if (bAssetsReady)
	{
		return true;
	}

	Mesh = LoadObject<USkeletalMesh>(nullptr, MeshPath);
	Material = LoadObject<UMaterialInterface>(nullptr, MatPath);
	WalkAnim = LoadObject<UAnimSequence>(nullptr, WalkPath);
	IdleAnim = LoadObject<UAnimSequence>(nullptr, IdlePath);

	bAssetsReady = Mesh && Material && WalkAnim && IdleAnim;
	if (!bAssetsReady && !bLoggedMissing)
	{
		UE_LOG(LogTemp, Warning, TEXT("CrabStride: Prototype 17 skeletal mesh, material or clips are missing."));
		bLoggedMissing = true;
	}
	else if (bAssetsReady && !bLoggedMissing)
	{
		UE_LOG(LogTemp, Log, TEXT("CrabStride: Prototype 17 walk and turn crabs are ready."));
		bLoggedMissing = true;
	}
	return bAssetsReady;
}

bool UCrabStrideSubsystem::IsCrabBody(const UInstancedStaticMeshComponent* Component) const
{
	if (!Component)
	{
		return false;
	}
	const UStaticMesh* Body = Component->GetStaticMesh();
	if (!Body)
	{
		return false;
	}
	const FString Name = Body->GetName();
	if (Name.Contains(TEXT("Print"), ESearchCase::IgnoreCase))
	{
		return false;
	}
	return Name.Contains(TEXT("Crab"), ESearchCase::IgnoreCase);
}

void UCrabStrideSubsystem::HideSourceCrabs(bool bHide)
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	for (TActorIterator<AActor> It(World); It; ++It)
	{
		TArray<UInstancedStaticMeshComponent*> Components;
		It->GetComponents<UInstancedStaticMeshComponent>(Components);
		for (UInstancedStaticMeshComponent* Component : Components)
		{
			if (!IsCrabBody(Component))
			{
				continue;
			}
			Component->SetVisibility(!bHide, true);
			Component->SetHiddenInGame(bHide, true);
			Component->SetCastShadow(!bHide);
		}
	}
	bHidSource = bHide;
}

bool UCrabStrideSubsystem::ReadAnimal(
	int32 Index,
	FVector& Location,
	float& FaceYaw,
	float& SizeCm,
	float& Gait,
	float& Speed,
	bool& bSheltering) const
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return false;
	}

	ALandWildlifeManager* Manager = nullptr;
	for (TActorIterator<ALandWildlifeManager> It(World); It; ++It)
	{
		Manager = *It;
		break;
	}
	if (!Manager || Index < 0 || Index >= Manager->GetAnimalCount())
	{
		return false;
	}

	const FLandAnimalInfo Info = Manager->GetAnimal(Index);
	Location = Info.Location;
	FaceYaw = Info.Yaw;
	Speed = Info.Speed;
	SizeCm = 64.f;
	Gait = 0.f;
	bSheltering = Info.bSheltering || Info.State == ELandState::Shelter || Info.State == ELandState::Pause || Info.State == ELandState::Forage;

	float BestDist = TNumericLimits<float>::Max();
	TArray<UInstancedStaticMeshComponent*> Components;
	Manager->GetComponents<UInstancedStaticMeshComponent>(Components);
	for (UInstancedStaticMeshComponent* Component : Components)
	{
		if (!IsCrabBody(Component))
		{
			continue;
		}
		const int32 Count = Component->GetInstanceCount();
		const int32 Stride = FMath::Max(Component->NumCustomDataFloats, 0);
		for (int32 Slot = 0; Slot < Count; ++Slot)
		{
			FTransform Xf;
			if (!Component->GetInstanceTransform(Slot, Xf, true))
			{
				continue;
			}
			const float Dist = FVector::DistSquared(Xf.GetLocation(), Location);
			if (Dist >= BestDist)
			{
				continue;
			}
			BestDist = Dist;
			FaceYaw = Xf.Rotator().Yaw;
			SizeCm = FMath::Max(Xf.GetScale3D().X * 32.f, 8.f);
			if (Stride >= 4 && Component->PerInstanceSMCustomData.Num() >= (Slot + 1) * Stride)
			{
				Gait = Component->PerInstanceSMCustomData[Slot * Stride + 1];
			}
		}
	}
	return BestDist < 25.f || BestDist == TNumericLimits<float>::Max();
}

void UCrabStrideSubsystem::SyncRigs(float DeltaTime)
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	ALandWildlifeManager* Manager = nullptr;
	for (TActorIterator<ALandWildlifeManager> It(World); It; ++It)
	{
		Manager = *It;
		break;
	}
	if (!Manager)
	{
		return;
	}

	const int32 Count = Manager->GetAnimalCount();
	while (Rigs.Num() < Count)
	{
		FActorSpawnParameters Spawn;
		Spawn.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		Spawn.ObjectFlags |= RF_Transient;
		ACrabStrideRig* Rig = World->SpawnActor<ACrabStrideRig>(ACrabStrideRig::StaticClass(), FTransform::Identity, Spawn);
		if (!Rig)
		{
			break;
		}
		Rig->Build(Mesh, Material, WalkAnim, IdleAnim);
		Rigs.Add(Rig);
	}

	for (int32 Index = 0; Index < Rigs.Num(); ++Index)
	{
		ACrabStrideRig* Rig = Rigs[Index];
		if (!Rig)
		{
			continue;
		}
		if (Index >= Count)
		{
			Rig->SetActorHiddenInGame(true);
			continue;
		}

		FVector Location;
		float FaceYaw, SizeCm, Gait, Speed;
		bool bSheltering = false;
		if (!ReadAnimal(Index, Location, FaceYaw, SizeCm, Gait, Speed, bSheltering))
		{
			Rig->SetActorHiddenInGame(true);
			continue;
		}
		Rig->SetActorHiddenInGame(false);
		Rig->Follow(DeltaTime, Location, FaceYaw, SizeCm, Gait, Speed, bSheltering);
	}
}

void UCrabStrideSubsystem::ClearRigs()
{
	for (ACrabStrideRig* Rig : Rigs)
	{
		if (Rig)
		{
			Rig->Destroy();
		}
	}
	Rigs.Reset();
}
