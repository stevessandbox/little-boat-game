#include "ShoreBirdManager.h"

#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "DrawDebugHelpers.h"
#include "DynamicRHI.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "RenderTimer.h"
#include "RHI.h"
#include "WaterBodyActor.h"
#include "WaterBodyComponent.h"

DEFINE_LOG_CATEGORY_STATIC(LogShoreBird, Log, All);

namespace BirdImpl
{
	FVector Dir(float YawDeg)
	{
		float S, C;
		FMath::SinCos(&S, &C, FMath::DegreesToRadians(YawDeg));
		return FVector(C, S, 0);
	}
	float YawOf(const FVector& V) { return FMath::RadiansToDegrees(FMath::Atan2(V.Y, V.X)); }
	float Ease(float Rate, float Dt) { return 1.f - FMath::Exp(-Rate * Dt); }
	float Dist2D(const FVector& A, const FVector& B) { return FVector::Dist2D(A, B); }
	bool RockName(const FString& S)
	{
		return S.Contains(TEXT("Rock")) || S.Contains(TEXT("Boulder")) || S.Contains(TEXT("Pebble")) || S.Contains(TEXT("Cliff"));
	}
	bool SoftVegetationName(const FString& S)
	{
		if (S.Contains(TEXT("Tree")) || S.Contains(TEXT("Palm")) || RockName(S))
		{
			return false;
		}
		return S.Contains(TEXT("Fern")) || S.Contains(TEXT("Bush")) || S.Contains(TEXT("Flower"))
			|| S.Contains(TEXT("Hibiscus")) || S.Contains(TEXT("Banana")) || S.Contains(TEXT("Broadleaf"))
			|| S.Contains(TEXT("Reed")) || S.Contains(TEXT("Vine")) || S.Contains(TEXT("Grass"))
			|| S.Contains(TEXT("Plant")) || S.Contains(TEXT("Creeper"));
	}
	bool Airborne(EBirdState State)
	{
		return State == EBirdState::Takeoff || State == EBirdState::Fly || State == EBirdState::Land;
	}
}
using namespace BirdImpl;

AShoreBirdManager::AShoreBirdManager()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void AShoreBirdManager::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	if (GetWorld() && GetWorld()->WorldType == EWorldType::Editor && Population)
	{
		Rebuild();
	}
}

void AShoreBirdManager::BeginPlay()
{
	Super::BeginPlay();
	Rebuild();
}

void AShoreBirdManager::Clear()
{
	Height.Reset(); SlopeZ.Reset(); Walkable.Reset();
	Perches.Reset(); Homes.Reset(); Birds.Reset();
	Threats.RemoveAll([](const FBirdDisturbance& B) { return !B.bVirtual; });
	Stats = FBirdStats();
	Clock = 0.f;
	SleepClock = 0.f;
}

int32 AShoreBirdManager::Cell(const FVector& P) const
{
	if (SizeX < 2 || SizeY < 2) return INDEX_NONE;
	const int32 X = FMath::FloorToInt((P.X - Origin.X) / CellSize);
	const int32 Y = FMath::FloorToInt((P.Y - Origin.Y) / CellSize);
	if (X < 0 || Y < 0 || X >= SizeX || Y >= SizeY) return INDEX_NONE;
	return Y * SizeX + X;
}

FVector AShoreBirdManager::CellCenter(int32 C) const
{
	return FVector(Origin.X + (C % SizeX + 0.5f) * CellSize, Origin.Y + (C / SizeX + 0.5f) * CellSize, 0);
}

bool AShoreBirdManager::WalkableCell(int32 C) const
{
	return Walkable.IsValidIndex(C) && Walkable[C] != 0;
}

bool AShoreBirdManager::HeightSampleValid(int32 X, int32 Y) const
{
	if (X < 0 || Y < 0 || X >= SizeX || Y >= SizeY) return false;
	const int32 C = Y * SizeX + X;
	return Height.IsValidIndex(C) && WalkableCell(C) && Height[C] > Water - 400.f;
}

float AShoreBirdManager::GroundZ(const FVector& P) const
{
	const int32 C = Cell(P);
	const float Fallback = Height.IsValidIndex(C) && Height[C] > Water - 400.f ? Height[C] : Water;
	if (SizeX < 2 || SizeY < 2 || CellSize <= 0.f) return Fallback;

	const float Fx = (P.X - Origin.X) / CellSize - 0.5f;
	const float Fy = (P.Y - Origin.Y) / CellSize - 0.5f;
	const int32 X0 = FMath::FloorToInt(Fx);
	const int32 Y0 = FMath::FloorToInt(Fy);
	const float Tx = Fx - float(X0);
	const float Ty = Fy - float(Y0);

	float WeightSum = 0.f, HeightSum = 0.f;
	int32 Valid = 0;
	for (int32 Iy = 0; Iy < 2; ++Iy)
	{
		for (int32 Ix = 0; Ix < 2; ++Ix)
		{
			const int32 X = X0 + Ix;
			const int32 Y = Y0 + Iy;
			if (!HeightSampleValid(X, Y)) continue;
			const float Weight = (Ix == 0 ? 1.f - Tx : Tx) * (Iy == 0 ? 1.f - Ty : Ty);
			WeightSum += Weight;
			HeightSum += Weight * Height[Y * SizeX + X];
			++Valid;
		}
	}
	if (Valid == 4) return HeightSum;
	if (Valid > 0 && WeightSum > KINDA_SMALL_NUMBER) return HeightSum / WeightSum;
	return Fallback;
}

float AShoreBirdManager::GetGroundHeight(FVector Location) const
{
	return GroundZ(Location);
}

bool AShoreBirdManager::IsWalkable(FVector Location) const
{
	return WalkableCell(Cell(Location));
}

bool AShoreBirdManager::Prepare()
{
	if (!Population || Population->Placements.IsEmpty()) return false;
	UWorld* World = GetWorld();
	const FVector Probe = Population->Placements[0].Center;
	Water = Probe.Z;
	if (bUseNativeWater)
	{
		for (TActorIterator<AWaterBody> It(World); It; ++It)
		{
			const UWaterBodyComponent* Body = It->GetWaterBodyComponent();
			if (!Body) continue;
			auto Q = Body->TryQueryWaterInfoClosestToWorldLocation(Probe, EWaterBodyQueryFlags::ComputeLocation);
			if (Q.HasValue() && !Q.GetValue().IsInExclusionVolume())
			{
				Water = Q.GetValue().GetWaterPlaneLocation().Z;
				break;
			}
		}
	}
	BakeGround();
	BakePerches();
	return Walkable.Contains(1) || Perches.Num() > 0;
}

void AShoreBirdManager::BakeGround()
{
	FBox2D Box(ForceInit);
	for (const FBirdPlacement& P : Population->Placements)
	{
		const float R = (P.Radius > 0.f ? P.Radius : 420.f) + 700.f;
		Box += FVector2D(P.Center) - R;
		Box += FVector2D(P.Center) + R;
	}
	Origin = Box.Min;
	CellSize = FMath::Max(CellSize, 40.f);
	SizeX = FMath::CeilToInt(Box.GetSize().X / CellSize) + 1;
	SizeY = FMath::CeilToInt(Box.GetSize().Y / CellSize) + 1;
	const int32 N = SizeX * SizeY;
	Height.SetNum(N); SlopeZ.SetNum(N); Walkable.SetNum(N);

	FCollisionQueryParams Params(SCENE_QUERY_STAT(BirdBake), true, this);
	for (TActorIterator<AWaterBody> It(GetWorld()); It; ++It) Params.AddIgnoredActor(*It);
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		const FString Label = It->GetActorLabel();
		const FString Name = It->GetName();
		bool bSoft = SoftVegetationName(Label) || SoftVegetationName(Name);
		if (!bSoft)
		{
			TArray<UStaticMeshComponent*> Meshes;
			It->GetComponents<UStaticMeshComponent>(Meshes);
			for (UStaticMeshComponent* MeshComp : Meshes)
			{
				if (MeshComp && MeshComp->GetStaticMesh() && SoftVegetationName(MeshComp->GetStaticMesh()->GetName()))
				{
					bSoft = true;
					break;
				}
			}
		}
		if (bSoft || It->GetClass()->GetName().Contains(TEXT("InstancedFoliage")))
		{
			Params.AddIgnoredActor(*It);
		}
	}

	const float MinSlopeZ = FMath::Cos(FMath::DegreesToRadians(26.f));
	for (int32 i = 0; i < N; ++i)
	{
		FVector C = CellCenter(i);
		FHitResult Hit;
		const bool bHit = GetWorld()->LineTraceSingleByChannel(Hit, FVector(C.X, C.Y, Water + 2500), FVector(C.X, C.Y, Water - 2500), ECC_WorldStatic, Params);
		Height[i] = bHit ? Hit.ImpactPoint.Z : Water - 500.f;
		SlopeZ[i] = bHit ? Hit.ImpactNormal.Z : 0.f;
		Walkable[i] = 0;
		if (!bHit) continue;
		const float Above = Height[i] - Water;
		if (Above < 14.f || Above > 180.f) continue;
		if (SlopeZ[i] < MinSlopeZ) continue;
		if (AActor* A = Hit.GetActor())
		{
			if (RockName(A->GetActorLabel()) || RockName(A->GetName()))
			{
				continue;
			}
		}
		Walkable[i] = 1;
	}
}

void AShoreBirdManager::BakePerches()
{
	Perches.Reset();
	FCollisionQueryParams Params(SCENE_QUERY_STAT(BirdPerch), true, this);
	for (TActorIterator<AWaterBody> It(GetWorld()); It; ++It) Params.AddIgnoredActor(*It);

	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		const FString Label = It->GetActorLabel();
		if (!RockName(Label) && !RockName(It->GetName())) continue;
		FVector OriginB, Extent;
		It->GetActorBounds(true, OriginB, Extent);
		if (OriginB.Z + Extent.Z < Water + 18.f) continue;
		if (OriginB.Z - Extent.Z > Water + 260.f) continue;
		if (OriginB.X < Origin.X - 200.f || OriginB.Y < Origin.Y - 200.f
			|| OriginB.X > Origin.X + SizeX * CellSize + 200.f
			|| OriginB.Y > Origin.Y + SizeY * CellSize + 200.f)
		{
			continue;
		}

		FBirdPerch Best;
		Best.Score = -1.f;
		const float SpanX = FMath::Max(Extent.X * 0.45f, 12.f);
		const float SpanY = FMath::Max(Extent.Y * 0.45f, 12.f);
		for (int32 iy = -1; iy <= 1; ++iy)
		{
			for (int32 ix = -1; ix <= 1; ++ix)
			{
				const FVector Probe(OriginB.X + ix * SpanX, OriginB.Y + iy * SpanY, 0.f);
				FHitResult Hit;
				if (!GetWorld()->LineTraceSingleByChannel(Hit, FVector(Probe.X, Probe.Y, Water + 2500), FVector(Probe.X, Probe.Y, Water - 200), ECC_WorldStatic, Params))
				{
					continue;
				}
				if (Hit.GetActor() != *It) continue;
				if (Hit.ImpactNormal.Z < 0.78f) continue;
				const float Above = Hit.ImpactPoint.Z - Water;
				if (Above < 16.f || Above > 240.f) continue;

				int32 Support = 0;
				for (int32 k = 0; k < 4; ++k)
				{
					const FVector Off = Dir(k * 90.f) * 14.f;
					FHitResult Near;
					if (GetWorld()->LineTraceSingleByChannel(Near, FVector(Hit.ImpactPoint.X + Off.X, Hit.ImpactPoint.Y + Off.Y, Hit.ImpactPoint.Z + 40.f), FVector(Hit.ImpactPoint.X + Off.X, Hit.ImpactPoint.Y + Off.Y, Hit.ImpactPoint.Z - 30.f), ECC_WorldStatic, Params)
						&& Near.GetActor() == *It
						&& FMath::Abs(Near.ImpactPoint.Z - Hit.ImpactPoint.Z) < 8.f)
					{
						++Support;
					}
				}
				if (Support < 2) continue;

				FHitResult Clear;
				if (GetWorld()->LineTraceSingleByChannel(Clear, Hit.ImpactPoint + FVector(0, 0, 6), Hit.ImpactPoint + FVector(0, 0, 56), ECC_WorldStatic, Params))
				{
					continue;
				}

				const float Score = Hit.ImpactNormal.Z * 2.f + Support * 0.2f + Above * 0.002f;
				if (Score > Best.Score)
				{
					Best.Label = FName(*Label);
					Best.Location = Hit.ImpactPoint + FVector(0, 0, 1.5f);
					Best.Radius = FMath::Clamp(FMath::Min(Extent.X, Extent.Y) * 0.35f, 18.f, 42.f);
					Best.Score = Score;
				}
			}
		}
		if (Best.Score > 0.f)
		{
			Perches.Add(Best);
		}
	}
}

bool AShoreBirdManager::NearestWalkable(const FBirdHome& Home, FVector& P, float Reach) const
{
	if (WalkableCell(Cell(P)) && Dist2D(P, FVector(Home.Center.X, Home.Center.Y, 0)) <= Home.Radius + 80.f)
	{
		P.Z = GroundZ(P);
		return true;
	}
	float Best = Reach;
	FVector Pick = P;
	bool bFound = false;
	for (int32 i = 0; i < 48; ++i)
	{
		const float Ang = i * 137.5f;
		const float Rad = Reach * FMath::Sqrt((i + 0.5f) / 48.f);
		FVector Q = FVector(Home.Center.X, Home.Center.Y, 0) + Dir(Ang) * Rad;
		if (!WalkableCell(Cell(Q))) continue;
		const float D = Dist2D(P, Q);
		if (D < Best) { Best = D; Pick = Q; bFound = true; }
	}
	if (!bFound) return false;
	Pick.Z = GroundZ(Pick);
	P = Pick;
	return true;
}

bool AShoreBirdManager::PerchFree(int32 PerchIndex, int32 IgnoreBird) const
{
	if (!Perches.IsValidIndex(PerchIndex)) return false;
	for (int32 i = 0; i < Birds.Num(); ++i)
	{
		if (i == IgnoreBird) continue;
		if (Birds[i].Perch == PerchIndex && !Airborne(Birds[i].State)) return false;
		if (Birds[i].LandPerch == PerchIndex) return false;
	}
	return true;
}

int32 AShoreBirdManager::FindPerch(const FVector& Near, float Reach, int32 IgnoreBird, bool bPreferFree) const
{
	int32 Best = INDEX_NONE;
	float BestScore = -1.e9f;
	for (int32 i = 0; i < Perches.Num(); ++i)
	{
		const float D = Dist2D(Near, Perches[i].Location);
		if (D > Reach) continue;
		if (bPreferFree && !PerchFree(i, IgnoreBird)) continue;
		const float Score = Perches[i].Score - D * 0.004f;
		if (Score > BestScore)
		{
			BestScore = Score;
			Best = i;
		}
	}
	return Best;
}

void AShoreBirdManager::SpawnBirds()
{
	Homes.Reset();
	Birds.Reset();
	const UBirdSpecies* Species = Population->Species;
	const float BaseSize = Species ? Species->Size : 22.f;
	const float SizeVar = Species ? Species->SizeVariation : 0.08f;
	int32 Spawned = 0;
	for (const FBirdPlacement& Place : Population->Placements)
	{
		FBirdHome Home;
		Home.Label = Place.Label;
		Home.Center = Place.Center;
		Home.Radius = Place.Radius > 0.f ? Place.Radius : 420.f;
		Home.bPreferPerch = Place.bPreferPerch;
		const int32 HomeIndex = Homes.Add(Home);
		for (int32 n = 0; n < Place.Count && Spawned < Population->MaxBirds; ++n)
		{
			FBird B;
			B.Home = HomeIndex;
			B.Seed = Rng.FRand();
			B.Nerve = Rng.FRandRange(0.78f, 1.22f);
			B.Delay = Rng.FRandRange(0.08f, 0.42f) * (1.15f - B.Nerve * 0.18f);
			B.Size = BaseSize * (1.f + Rng.FRandRange(-SizeVar, SizeVar));
			B.bPreferPerch = Place.bPreferPerch;
			B.Face = B.Yaw = Rng.FRandRange(-180.f, 180.f);
			B.ThinkClock = Rng.FRandRange(0.f, 0.2f);

			FVector P = Place.Center;
			int32 Perch = B.bPreferPerch ? FindPerch(P, Home.Radius + 520.f, INDEX_NONE, true) : INDEX_NONE;
			if (Perch != INDEX_NONE)
			{
				B.Perch = Perch;
				B.Pos = Perches[Perch].Location;
				B.Rest = EBirdState::Perch;
				Enter(B, EBirdState::Perch, Rand(2.4f, 5.6f));
			}
			else
			{
				NearestWalkable(Home, P, Home.Radius + 200.f);
				B.Pos = P;
				B.Rest = EBirdState::GroundIdle;
				Enter(B, EBirdState::GroundIdle, Rand(1.2f, 2.8f));
			}
			B.Target = B.Pos;
			Birds.Add(B);
			++Spawned;
		}
	}
}

void AShoreBirdManager::Rebuild()
{
	Clear();
	if (!Prepare())
	{
		UE_LOG(LogShoreBird, Warning, TEXT("ShoreBird rebuild failed: missing population or habitat."));
		return;
	}
	Rng.Initialize(Population->Seed);
	SpawnBirds();
	if (GetWorld() && GetWorld()->IsGameWorld())
	{
		CollectDisturbances();
	}
	Stats.Birds = Birds.Num();
	Stats.Perches = Perches.Num();
	Stats.WalkableCells = 0;
	for (uint8 W : Walkable) Stats.WalkableCells += W;
	Stats.WaterLevel = Water;
	UE_LOG(LogShoreBird, Log, TEXT("Spawned %d birds, %d perches, %d walkable cells"), Birds.Num(), Perches.Num(), Stats.WalkableCells);
}

void AShoreBirdManager::CollectDisturbances()
{
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		if (!DisturbanceTag.IsNone() && It->ActorHasTag(DisturbanceTag))
		{
			FBirdDisturbance& B = Threats.AddDefaulted_GetRef();
			B.Actor = *It;
			B.Pos = It->GetActorLocation();
			B.Radius = 160.f;
		}
	}
}

void AShoreBirdManager::UpdateDisturbances(float Dt)
{
	for (int32 i = Threats.Num() - 1; i >= 0; --i)
	{
		FBirdDisturbance& B = Threats[i];
		if (B.bVirtual) { B.Pos += B.Vel * Dt; continue; }
		AActor* A = B.Actor.Get();
		if (!A) { Threats.RemoveAt(i); continue; }
		const FVector P = A->GetActorLocation();
		FVector V = (P - B.Pos) / FMath::Max(Dt, 1e-4f);
		V.Z = 0;
		if (V.Size() > 5000) V = FVector::ZeroVector;
		B.Vel = FMath::Lerp(B.Vel, V, Ease(6.f, Dt));
		B.Pos = P;
	}
}

void AShoreBirdManager::Enter(FBird& B, EBirdState State, float Limit)
{
	B.State = State;
	B.StateTime = 0.f;
	B.StateLimit = Limit;
}

bool AShoreBirdManager::PickHop(FBird& B)
{
	const FBirdHome& Home = Homes[B.Home];
	for (int32 i = 0; i < 10; ++i)
	{
		FVector P = B.Pos + Dir(Rng.FRandRange(-180.f, 180.f)) * Rng.FRandRange(50.f, 140.f);
		if (Dist2D(P, FVector(Home.Center.X, Home.Center.Y, 0)) > Home.Radius + 60.f) continue;
		if (!WalkableCell(Cell(P))) continue;
		P.Z = GroundZ(P);
		B.Target = P;
		B.Perch = INDEX_NONE;
		return true;
	}
	return false;
}

FVector AShoreBirdManager::FlightPoint(const FBird& B, float T) const
{
	const float U = 1.f - T;
	const FVector Mid = (B.FlightStart + B.FlightEnd) * 0.5f + FVector(0, 0, B.FlightPeak);
	return U * U * B.FlightStart + 2.f * U * T * Mid + T * T * B.FlightEnd;
}

bool AShoreBirdManager::ValidateFlight(const FVector& Start, const FVector& End, float Peak) const
{
	FBird Probe;
	Probe.FlightStart = Start;
	Probe.FlightEnd = End;
	Probe.FlightPeak = Peak;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(BirdFlight), true, this);
	for (TActorIterator<AWaterBody> It(GetWorld()); It; ++It) Params.AddIgnoredActor(*It);
	for (int32 i = 2; i <= 8; ++i)
	{
		const float T = i / 10.f;
		const FVector P = FlightPoint(Probe, T);
		if (P.Z < Water + 20.f) return false;
		FHitResult Hit;
		if (GetWorld()->SweepSingleByChannel(Hit, P, P + FVector(0, 0, 1), FQuat::Identity, ECC_WorldStatic, FCollisionShape::MakeSphere(16.f), Params))
		{
			return false;
		}
	}
	return true;
}

bool AShoreBirdManager::PickFlight(FBird& B, bool bFlee)
{
	const FBirdHome& Home = Homes[B.Home];
	TArray<FVector, TInlineAllocator<12>> Lands;
	TArray<int32, TInlineAllocator<12>> LandPerches;

	const int32 Self = Birds.IndexOfByPredicate([&](const FBird& Other) { return &Other == &B; });
	for (int32 i = 0; i < Perches.Num(); ++i)
	{
		if (!PerchFree(i, Self)) continue;
		const float D = Dist2D(B.Pos, Perches[i].Location);
		if (D < MinFlight * 0.55f || D > MaxFlight) continue;
		if (bFlee && Dist2D(Perches[i].Location, B.Threat) < Dist2D(B.Pos, B.Threat) + 80.f) continue;
		Lands.Add(Perches[i].Location);
		LandPerches.Add(i);
	}

	for (int32 i = 0; i < 10; ++i)
	{
		FVector Away = bFlee ? (B.Pos - B.Threat).GetSafeNormal2D() : Dir(Rng.FRandRange(-180.f, 180.f));
		if (Away.IsNearlyZero()) Away = Dir(B.Face);
		FVector P = B.Pos + Away * Rng.FRandRange(MinFlight, MaxFlight) + Dir(Rng.FRandRange(-50.f, 50.f)) * 80.f;
		if (!bFlee && Dist2D(P, FVector(Home.Center.X, Home.Center.Y, 0)) > Home.Radius + 280.f) continue;
		if (!WalkableCell(Cell(P))) continue;
		P.Z = GroundZ(P);
		Lands.Add(P);
		LandPerches.Add(INDEX_NONE);
	}

	for (int32 Attempt = 0; Attempt < Lands.Num(); ++Attempt)
	{
		const int32 Pick = bFlee ? Attempt : Rng.RandHelper(Lands.Num());
		const FVector End = Lands[Pick];
		const float Dist = Dist2D(B.Pos, End);
		const float Peak = FMath::Clamp(150.f + Dist * 0.14f, 150.f, 300.f);
		if (!ValidateFlight(B.Pos, End, Peak))
		{
			++Stats.RejectedFlights;
			continue;
		}
		B.FlightStart = B.Pos;
		B.FlightEnd = End;
		B.FlightPeak = Peak;
		B.FlightDur = FMath::Clamp(Dist / FlightSpeed, 0.85f, 2.4f);
		B.FlightT = 0.f;
		B.LandPerch = LandPerches[Pick];
		B.Target = End;
		B.Face = YawOf(End - B.Pos);
		return true;
	}
	return false;
}

void AShoreBirdManager::Sense(FBird& B, int32 Index, float Dt)
{
	B.bThreat = false;
	if (Airborne(B.State)) return;

	float Closest = 1.e9f;
	for (const FBirdDisturbance& Threat : Threats)
	{
		if (Threat.Vel.Size2D() < MinDisturbanceSpeed) continue;
		FVector From = Threat.Pos, To = Threat.Pos + Threat.Vel * 1.1f, P = B.Pos;
		From.Z = To.Z = P.Z = 0;
		const FVector Near = FMath::ClosestPointOnSegment(P, From, To);
		const float R = Awareness * B.Nerve + Threat.Radius;
		const float D = Dist2D(P, Near);
		if (D < R && D < Closest)
		{
			Closest = D;
			B.bThreat = true;
			B.Threat = Threat.Pos;
		}
	}

	if (!B.bThreat)
	{
		for (int32 i = 0; i < Birds.Num(); ++i)
		{
			if (i == Index) continue;
			if (Birds[i].State != EBirdState::Takeoff && Birds[i].State != EBirdState::Alert) continue;
			const float D = Dist2D(B.Pos, Birds[i].Pos);
			if (D > ContagionRadius) continue;
			const float Chance = 0.28f + 0.42f * (1.f - D / ContagionRadius) * (1.15f - B.Nerve * 0.2f);
			if (Rng.FRand() < Chance * Dt * 3.2f)
			{
				B.bThreat = true;
				B.Threat = Birds[i].Threat.IsNearlyZero() ? Birds[i].Pos : Birds[i].Threat;
				break;
			}
		}
	}

	if (!B.bThreat)
	{
		B.Alarm = -1.f;
		if (B.State == EBirdState::Alert)
		{
			Enter(B, B.Rest, B.Rest == EBirdState::Perch ? Rand(1.6f, 3.4f) : Rand(0.8f, 1.8f));
		}
		return;
	}

	if (B.State != EBirdState::Alert && B.State != EBirdState::Takeoff)
	{
		Enter(B, EBirdState::Alert, B.Delay + 0.35f);
		B.Alarm = B.Delay;
		B.Face = YawOf(B.Threat - B.Pos);
	}
	B.Alarm -= Dt;
}

void AShoreBirdManager::Think(FBird& B, int32 Index)
{
	if (Airborne(B.State) || B.State == EBirdState::Settle) return;

	if (B.State == EBirdState::Alert)
	{
		if (B.Alarm > 0.f) return;
		if (PickFlight(B, true))
		{
			B.Perch = INDEX_NONE;
			Enter(B, EBirdState::Takeoff, 0.38f);
			++Stats.Flights;
		}
		else if (PickHop(B))
		{
			Enter(B, EBirdState::Hop, 1.1f);
		}
		else
		{
			Enter(B, B.Rest, 0.8f);
		}
		return;
	}

	if (B.StateTime < B.StateLimit) return;

	if (B.State == EBirdState::Perch)
	{
		if (Rng.FRand() < 0.38f && PickHop(B))
		{
			B.Target.Z = GroundZ(B.Target);
			if (PickFlight(B, false) && Rng.FRand() < 0.45f)
			{
				Enter(B, EBirdState::Takeoff, 0.34f);
				++Stats.Flights;
			}
			else
			{
				Enter(B, EBirdState::Hop, 1.4f);
			}
		}
		else
		{
			B.Face += Rand(-40.f, 40.f);
			Enter(B, EBirdState::Perch, Rand(2.2f, 5.4f));
		}
		return;
	}

	if (B.State == EBirdState::GroundIdle)
	{
		const int32 Nearby = B.bPreferPerch ? FindPerch(B.Pos, 260.f, Index, true) : INDEX_NONE;
		if (Nearby != INDEX_NONE && Rng.FRand() < 0.55f && PickFlight(B, false))
		{
			Enter(B, EBirdState::Takeoff, 0.34f);
			++Stats.Flights;
		}
		else if (PickHop(B))
		{
			Enter(B, EBirdState::Hop, 1.3f);
		}
		else
		{
			Enter(B, EBirdState::GroundIdle, Rand(1.0f, 2.4f));
		}
		return;
	}

	if (B.State == EBirdState::Hop)
	{
		if (B.bPreferPerch)
		{
			const int32 Nearby = FindPerch(B.Pos, 220.f, Index, true);
			if (Nearby != INDEX_NONE && Dist2D(B.Pos, Perches[Nearby].Location) < 90.f)
			{
				B.Perch = Nearby;
				B.Pos = Perches[Nearby].Location;
				B.Rest = EBirdState::Perch;
				Enter(B, EBirdState::Settle, 0.55f);
				return;
			}
		}
		B.Rest = EBirdState::GroundIdle;
		Enter(B, EBirdState::GroundIdle, Rand(0.8f, 2.0f));
	}
}

void AShoreBirdManager::Move(FBird& B, float Dt)
{
	B.StateTime += Dt;
	const float Turn = 280.f * Dt;

	if (B.State == EBirdState::Hop)
	{
		FVector To = B.Target - B.Pos;
		To.Z = 0;
		const float Dist = To.Size();
		B.Face = Dist > 4.f ? YawOf(To) : B.Face;
		B.Yaw = FMath::FixedTurn(B.Yaw, B.Face, Turn);
		B.Speed = 78.f;
		if (Dist <= B.Speed * Dt)
		{
			B.Pos.X = B.Target.X;
			B.Pos.Y = B.Target.Y;
			B.Speed = 0.f;
			B.Pos.Z = GroundZ(B.Pos);
		}
		else
		{
			B.Pos += To.GetSafeNormal() * B.Speed * Dt;
			B.HopPhase += Dt * 9.5f;
			B.Pos.Z = GroundZ(B.Pos) + FMath::Abs(FMath::Sin(B.HopPhase)) * 7.5f;
		}
		return;
	}

	if (B.State == EBirdState::Takeoff)
	{
		const float T = FMath::Clamp(B.StateTime / FMath::Max(B.StateLimit, 0.05f), 0.f, 1.f);
		B.Pos = FMath::Lerp(B.FlightStart, FlightPoint(B, 0.12f), T);
		B.Yaw = FMath::FixedTurn(B.Yaw, B.Face, Turn * 1.4f);
		B.Speed = FlightSpeed * 0.45f;
		if (T >= 1.f)
		{
			B.FlightT = 0.12f;
			Enter(B, EBirdState::Fly, B.FlightDur);
		}
		return;
	}

	if (B.State == EBirdState::Fly)
	{
		B.FlightT = FMath::Clamp(B.FlightT + Dt / FMath::Max(B.FlightDur, 0.2f), 0.f, 1.f);
		const FVector Next = FlightPoint(B, B.FlightT);
		B.Face = YawOf(Next - B.Pos);
		B.Yaw = FMath::FixedTurn(B.Yaw, B.Face, Turn * 1.6f);
		B.Pos = Next;
		B.Speed = FlightSpeed;
		if (B.FlightT >= 0.92f)
		{
			Enter(B, EBirdState::Land, 0.42f);
		}
		return;
	}

	if (B.State == EBirdState::Land)
	{
		const float T = FMath::Clamp(B.StateTime / FMath::Max(B.StateLimit, 0.05f), 0.f, 1.f);
		B.Pos = FMath::Lerp(FlightPoint(B, 0.92f), B.FlightEnd, T);
		B.Speed = FlightSpeed * (1.f - T) * 0.4f;
		B.Yaw = FMath::FixedTurn(B.Yaw, B.Face, Turn);
		if (T >= 1.f)
		{
			B.Pos = B.FlightEnd;
			B.Perch = B.LandPerch;
			B.LandPerch = INDEX_NONE;
			B.Speed = 0.f;
			if (B.Perch != INDEX_NONE && Perches.IsValidIndex(B.Perch))
			{
				B.Pos = Perches[B.Perch].Location;
				B.Rest = EBirdState::Perch;
			}
			else
			{
				B.Pos.Z = GroundZ(B.Pos);
				B.Rest = EBirdState::GroundIdle;
			}
			Enter(B, EBirdState::Settle, 0.7f);
		}
		return;
	}

	if (B.State == EBirdState::Settle)
	{
		B.Speed = 0.f;
		if (B.Perch != INDEX_NONE && Perches.IsValidIndex(B.Perch))
		{
			B.Pos = Perches[B.Perch].Location;
		}
		else
		{
			B.Pos.Z = GroundZ(B.Pos);
		}
		if (B.StateTime >= B.StateLimit)
		{
			Enter(B, B.Rest, B.Rest == EBirdState::Perch ? Rand(2.0f, 4.8f) : Rand(0.9f, 2.2f));
		}
		return;
	}

	B.Speed = 0.f;
	B.Yaw = FMath::FixedTurn(B.Yaw, B.Face, Turn * 0.55f);
	if (B.State == EBirdState::Perch && B.Perch != INDEX_NONE && Perches.IsValidIndex(B.Perch))
	{
		B.Pos = Perches[B.Perch].Location;
	}
	else if (B.State == EBirdState::GroundIdle || B.State == EBirdState::Alert)
	{
		if (B.Perch != INDEX_NONE && Perches.IsValidIndex(B.Perch) && B.State == EBirdState::Alert)
		{
			B.Pos = Perches[B.Perch].Location;
		}
		else
		{
			B.Pos.Z = GroundZ(B.Pos);
		}
	}
}

void AShoreBirdManager::Step(float Dt)
{
	UpdateDisturbances(Dt);
	const float Interval = 1.f / FMath::Max(DecisionRate, 0.5f);
	for (int32 i = 0; i < Birds.Num(); ++i)
	{
		FBird& B = Birds[i];
		if (Asleep()) continue;
		Sense(B, i, Dt);
		B.ThinkClock -= Dt;
		if (B.ThinkClock <= 0.f)
		{
			B.ThinkClock += Interval;
			Think(B, i);
		}
		Move(B, Dt);
	}
}

void AShoreBirdManager::Tick(float Dt)
{
	Super::Tick(Dt);
	if (bPaused || Birds.IsEmpty()) return;
	SleepClock -= Dt;
	if (SleepClock <= 0.f)
	{
		SleepClock = 1.f;
		bSleeping = false;
		if (APlayerController* PC = GetWorld()->GetFirstPlayerController())
		{
			FVector Eye; FRotator Rot;
			PC->GetPlayerViewPoint(Eye, Rot);
			bSleeping = SleepDistance > 0.f && Homes.Num() > 0
				&& FVector2D::Distance(FVector2D(Eye), FVector2D(Homes[0].Center)) > SleepDistance + 800.f;
		}
	}
	const double T0 = FPlatformTime::Seconds();
	Step(FMath::Min(Dt, 0.1f));
	Stats.SimulationMs = float((FPlatformTime::Seconds() - T0) * 1000.0);
	Clock += Dt;
	Stats.Time = Clock;
	Stats.Birds = Birds.Num();
	Stats.Perches = Perches.Num();
	Stats.Disturbances = Threats.Num();
	Stats.Airborne = Stats.Perched = Stats.Hopping = Stats.Alerts = 0;
	for (const FBird& B : Birds)
	{
		if (Airborne(B.State)) ++Stats.Airborne;
		if (B.State == EBirdState::Perch) ++Stats.Perched;
		if (B.State == EBirdState::Hop) ++Stats.Hopping;
		if (B.State == EBirdState::Alert) ++Stats.Alerts;
	}
	if (bDrawDebug) DrawDebug();
}

void AShoreBirdManager::Advance(float Seconds)
{
	const float StepDt = 1.f / 30.f;
	float Left = Seconds;
	while (Left > 0.f)
	{
		Step(FMath::Min(StepDt, Left));
		Left -= StepDt;
	}
}

void AShoreBirdManager::SetVirtualDisturbance(bool bEnabled, FVector Location, FVector Velocity)
{
	Threats.RemoveAll([](const FBirdDisturbance& B) { return B.bVirtual; });
	if (!bEnabled) return;
	FBirdDisturbance& B = Threats.AddDefaulted_GetRef();
	B.bVirtual = true;
	B.Pos = Location;
	B.Vel = Velocity;
	B.Radius = 160.f;
}

FBirdInfo AShoreBirdManager::GetBird(int32 Index) const
{
	FBirdInfo Info;
	if (!Birds.IsValidIndex(Index)) return Info;
	const FBird& B = Birds[Index];
	Info.Index = Index;
	Info.Placement = Homes.IsValidIndex(B.Home) ? Homes[B.Home].Label : NAME_None;
	Info.State = B.State;
	Info.Location = B.Pos;
	Info.Yaw = B.Yaw;
	Info.Speed = B.Speed;
	Info.Size = B.Size;
	Info.Nerve = B.Nerve;
	Info.Perch = B.Perch;
	Info.bAirborne = Airborne(B.State);
	return Info;
}

FBirdPerch AShoreBirdManager::GetPerch(int32 Index) const
{
	return Perches.IsValidIndex(Index) ? Perches[Index] : FBirdPerch();
}

FBirdStats AShoreBirdManager::GetStats() const
{
	return Stats;
}

FVector AShoreBirdManager::GetFrameCosts()
{
	return FVector(FPlatformTime::ToMilliseconds(GGameThreadTime), FPlatformTime::ToMilliseconds(GRenderThreadTime),
		FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()));
}

void AShoreBirdManager::DrawDebug() const
{
	UWorld* World = GetWorld();
	if (!World) return;
	for (const FBirdPerch& P : Perches)
	{
		DrawDebugSphere(World, P.Location, 12.f, 8, FColor::Yellow, false, -1.f, 0, 1.2f);
	}
	for (const FBird& B : Birds)
	{
		DrawDebugSphere(World, B.Pos, 10.f, 8, Airborne(B.State) ? FColor::Cyan : FColor::Green, false, -1.f, 0, 1.1f);
	}
}
