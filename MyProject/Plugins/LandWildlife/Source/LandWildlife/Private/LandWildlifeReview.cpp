#include "LandWildlifeManager.h"

#include "DynamicRHI.h"
#include "RenderTimer.h"
#include "RHI.h"

FLandStats ALandWildlifeManager::GetStats() const
{
	FLandStats S = Stats;
	S.Time = Clock;
	S.Disturbances = Threats.Num();
	S.Animals = Animals.Num();
	S.Batches = Batches.Num();
	S.Shelters = Shelters.Num();
	S.WalkableCells = 0;
	for (uint8 W : Walkable) S.WalkableCells += W;
	S.Footprints = GetFootprintCount();
	S.FootprintCap = Prints.Num();
	S.FootprintBatches = FootprintComponent ? 1 : 0;
	S.FootprintMs = Stats.FootprintMs;
	S.SeparationMs = Stats.SeparationMs;
	S.PairStamps = PairStamps;
	S.PairNudges = PairNudges;
	S.PairSkips = PairSkips;
	S.GaitStamps = GaitStamps;
	S.ActiveBrains = S.Retreating = S.Sheltering = S.Foraging = 0;
	for (const FLandAnimal& A : Animals)
	{
		if (!Asleep(A.Kind)) ++S.ActiveBrains;
		if (A.State == ELandState::Retreat) ++S.Retreating;
		if (A.State == ELandState::Shelter) ++S.Sheltering;
		if (A.State == ELandState::Forage) ++S.Foraging;
	}
	return S;
}

FLandAnimalInfo ALandWildlifeManager::GetAnimal(int32 Index) const
{
	FLandAnimalInfo I;
	if (!Animals.IsValidIndex(Index)) return I;
	const FLandAnimal& A = Animals[Index];
	I.Index = Index;
	I.Placement = Kinds[A.Kind].Label;
	I.State = A.State;
	I.Location = A.Pos;
	I.Yaw = A.Face;
	I.Speed = A.Speed;
	I.Fear = A.Fear;
	I.bSheltering = A.State == ELandState::Shelter;
	return I;
}

float ALandWildlifeManager::GetGroundHeight(FVector Location) const
{
	return GroundZ(Location);
}

bool ALandWildlifeManager::IsWalkable(FVector Location) const
{
	return WalkableCell(Cell(Location));
}

FVector ALandWildlifeManager::GetFrameCosts()
{
	return FVector(FPlatformTime::ToMilliseconds(GGameThreadTime), FPlatformTime::ToMilliseconds(GRenderThreadTime),
		FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()));
}

void ALandWildlifeManager::SetVirtualDisturbance(bool bEnabled, FVector Location, FVector Velocity)
{
	Threats.RemoveAll([](const FLandDisturbance& B) { return B.bVirtual; });
	if (!bEnabled) return;
	FLandDisturbance& B = Threats.AddDefaulted_GetRef();
	B.bVirtual = true;
	B.Pos = Location;
	B.Vel = Velocity;
	B.Radius = 160.f;
}

void ALandWildlifeManager::DriveActor(AActor* Actor, FVector From, FVector To, float Speed)
{
	if (!Actor) return;
	Driven = Actor;
	DriveHome = Actor->GetActorLocation();
	DriveHomeRot = Actor->GetActorRotation();
	Actor->SetActorLocation(From);
	DriveTo = To;
	DriveVel = (To - From).GetSafeNormal() * Speed;
	for (FLandDisturbance& B : Threats) if (B.Actor == Actor) { B.Pos = From; B.Vel = DriveVel; }
}

void ALandWildlifeManager::ReleaseActor()
{
	if (AActor* A = Driven.Get())
	{
		A->SetActorLocationAndRotation(DriveHome, DriveHomeRot);
		for (FLandDisturbance& B : Threats) if (B.Actor == A) { B.Pos = DriveHome; B.Vel = FVector::ZeroVector; }
	}
	Driven.Reset();
	DriveVel = FVector::ZeroVector;
}
