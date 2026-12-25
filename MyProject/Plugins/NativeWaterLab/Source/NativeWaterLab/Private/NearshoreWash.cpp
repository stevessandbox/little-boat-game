#include "NearshoreWash.h"

#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Texture2D.h"
#include "EngineUtils.h"
#include "GerstnerWaterWaves.h"
#include "GerstnerWaveEvaluation.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "WaterBodyComponent.h"
#include "WaterBodyOceanActor.h"
#include "WaterBodyTypes.h"
#include "WaterSubsystem.h"
#include "WaterWaves.h"
#include "Misc/Parse.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

namespace
{
	constexpr float CellCm = 12.f;
	constexpr float MinXCm = -4000.f;
	constexpr float MaxXCm = 4000.f;
	constexpr float MinYCm = -4600.f;
	constexpr float MaxYCm = -1800.f;
	constexpr float WetFadeCm = 36.f;
	constexpr float SpeedSampleDt = 0.05f;
	constexpr int32 LineSmooth = 4;
	constexpr int32 FrontSmooth = 10;
	constexpr float MinFilmCm = 28.f;
	constexpr float ResimStep = 1.f / 30.f;
	constexpr float MaxIntegrateDt = 0.05f;
	constexpr float TimeEpsilon = 1.e-4f;

	float SmoothStep(float Low, float High, float Value)
	{
		if (High == Low)
		{
			return Value < Low ? 0.f : 1.f;
		}
		const float T = FMath::Clamp((Value - Low) / (High - Low), 0.f, 1.f);
		return T * T * (3.f - 2.f * T);
	}

	struct FWashUpload
	{
		FUpdateTextureRegion2D Region;
		TArray<FFloat16Color> Bytes;
	};
}

ANearshoreWash::ANearshoreWash()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PostPhysics;
	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("WashRoot")));
}

void ANearshoreWash::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	if (!IsRunningCommandlet())
	{
		BindMaterials();
		ResetWash();
		StepWash(0.f);
	}
}

void ANearshoreWash::BeginPlay()
{
	Super::BeginPlay();
	if (FParse::Param(FCommandLine::Get(), TEXT("NW04HideWash")) ||
		FParse::Param(FCommandLine::Get(), TEXT("NW04DisableWash")))
	{
		SheetAmount = 0.f;
		WetAmount = 0.f;
	}
	if (FParse::Param(FCommandLine::Get(), TEXT("NW04DisableWash")))
	{
		SetActorTickEnabled(false);
		BindMaterials();
		PublishMaterials();
		return;
	}
	BindMaterials();
	ResetWash();
	StepWash(0.f);
}

void ANearshoreWash::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	StepWash(DeltaSeconds);
}

void ANearshoreWash::SetDebugMode(float Mode)
{
	DebugMode = Mode;
	PublishMaterials();
}

void ANearshoreWash::SetSheetAmount(float Amount)
{
	SheetAmount = Amount;
	PublishMaterials();
}

void ANearshoreWash::SetFreezeWash(bool bFreeze)
{
	bFreezeWash = bFreeze;
}

void ANearshoreWash::DumpProfile()
{
	FString Text = TEXT("i,x_cm,line_cm,front_cm\n");
	for (int32 I = 0; I < Width; I += 8)
	{
		const float XCm = MinXCm + (float(I) + 0.5f) * CellCm;
		Text += FString::Printf(TEXT("%d,%.1f,%.1f,%.1f\n"), I, XCm, LineYCm[I], FrontYCm[I]);
	}
	const FString Path = FPaths::ProjectSavedDir() / TEXT("NativeWaterLab_NW04/front_profile.csv");
	FFileHelper::SaveStringToFile(Text, *Path);
}

void ANearshoreWash::FindOcean()
{
	OceanActor.Reset();
	OceanBody.Reset();
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}
	for (TActorIterator<AWaterBodyOcean> It(World); It; ++It)
	{
		OceanActor = *It;
		OceanBody = It->GetWaterBodyComponent();
		break;
	}
}

void ANearshoreWash::CacheWaveSummary()
{
	DominantWaveHeightCm = 0.f;
	DominantDirection = FVector2D(0.f, 1.f);
	UWaterBodyComponent* Body = OceanBody.Get();
	if (!Body)
	{
		return;
	}
	const UWaterWavesBase* WavesBase = Body->GetWaterWaves();
	const UGerstnerWaterWaves* Gerstner = WavesBase ? Cast<UGerstnerWaterWaves>(WavesBase->GetWaterWaves()) : nullptr;
	if (!Gerstner)
	{
		return;
	}
	FVector2D Weighted = FVector2D::ZeroVector;
	float Weight = 0.f;
	for (const FGerstnerWave& Wave : Gerstner->GetGerstnerWaves())
	{
		const float Amp = FMath::Max(Wave.Amplitude, 0.f);
		Weighted += FVector2D(Wave.Direction.X, Wave.Direction.Y) * Amp;
		Weight += Amp;
		DominantWaveHeightCm += Amp;
	}
	if (Weight > KINDA_SMALL_NUMBER)
	{
		DominantDirection = Weighted.GetSafeNormal();
	}
}

void ANearshoreWash::BindMaterials()
{
	SheetMID = nullptr;
	SandMID = nullptr;
	SheetMesh = nullptr;
	BoundMeshes = 0;
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}
	FindOcean();
	CacheWaveSummary();
	for (TActorIterator<AActor> It(World); It; ++It)
	{
		TArray<UStaticMeshComponent*> Meshes;
		It->GetComponents<UStaticMeshComponent>(Meshes);
		for (UStaticMeshComponent* Mesh : Meshes)
		{
			UMaterialInterface* Current = Mesh->GetMaterial(0);
			if (!Current)
			{
				continue;
			}
			const bool bSheet = SheetMaterial &&
				(Current == SheetMaterial || Current->GetMaterial() == SheetMaterial->GetMaterial());
			const bool bSand = SandMaterial &&
				(Current == SandMaterial || Current->GetMaterial() == SandMaterial->GetMaterial());
			if (!bSheet && !bSand)
			{
				continue;
			}
			UMaterialInstanceDynamic* MID = Cast<UMaterialInstanceDynamic>(Current);
			if (!MID)
			{
				MID = Mesh->CreateDynamicMaterialInstance(0, bSheet ? SheetMaterial.Get() : SandMaterial.Get());
			}
			if (!MID)
			{
				continue;
			}
			if (bSheet)
			{
				SheetMID = MID;
				SheetMesh = Mesh;
				Mesh->SetVisibility(false);
			}
			else
			{
				SandMID = MID;
			}
			++BoundMeshes;
		}
	}
}

void ANearshoreWash::EnsureResources()
{
	Width = FMath::RoundToInt((MaxXCm - MinXCm) / CellCm);
	Height = FMath::RoundToInt((MaxYCm - MinYCm) / CellCm);
	const int32 Count = Width * Height;
	if (LineYCm.Num() != Width)
	{
		LineYCm.SetNumZeroed(Width);
		FrontYCm.SetNumZeroed(Width);
		PrevFrontYCm.SetNumZeroed(Width);
		bHasState = false;
	}
	if (Wetness.Num() != Count)
	{
		Wetness.SetNumZeroed(Count);
	}
	Pixels.SetNumUninitialized(Count);
	if (StateTexture && (StateTexture->GetSizeX() != Width || StateTexture->GetSizeY() != Height))
	{
		if (bTextureRooted)
		{
			StateTexture->RemoveFromRoot();
			bTextureRooted = false;
		}
		StateTexture = nullptr;
	}
	if (!StateTexture)
	{
		StateTexture = UTexture2D::CreateTransient(Width, Height, PF_FloatRGBA, TEXT("NW04WashState"));
		if (StateTexture)
		{
			StateTexture->SRGB = false;
			StateTexture->Filter = TF_Bilinear;
			StateTexture->AddressX = TA_Clamp;
			StateTexture->AddressY = TA_Clamp;
			StateTexture->CompressionSettings = TC_HDR;
			StateTexture->NeverStream = true;
			StateTexture->AddToRoot();
			bTextureRooted = true;
			StateTexture->UpdateResource();
		}
	}
}

float ANearshoreWash::TerrainHeightCm(float XCm, float YCm) const
{
	const float YM = YCm * 0.01f;
	const float ShoreYM = ShoreYCm * 0.01f;
	if (YM >= ShoreYM)
	{
		return FMath::Min(220.f, BeachSlope * (YM - ShoreYM) * 100.f);
	}
	return FMath::Max(-650.f, (-0.12f - 0.14f * (ShoreYM - YM)) * 100.f);
}

float ANearshoreWash::SampleWaveHeightCm(float XCm, float YCm, float TimeSeconds) const
{
	UWaterBodyComponent* Body = OceanBody.Get();
	if (!Body)
	{
		return 0.f;
	}
	const float TerrainZ = TerrainHeightCm(XCm, YCm);
	const float OceanZ = Body->GetComponentLocation().Z;
	const float Depth = FMath::Max(OceanZ - TerrainZ, 8.f);
	const UWaterWavesBase* WavesBase = Body->GetWaterWaves();
	if (!WavesBase)
	{
		return 0.f;
	}
	const FVector Position(XCm, YCm, OceanZ);
	const float Raw = WavesBase->GetSimpleWaveHeightAtPosition(Position, Depth, TimeSeconds);
	const float Attenuation = GerstnerWaveEvaluation::GetWaveAttenuationFactor(Depth, Body->TargetWaveMaskDepth);
	return Raw * Attenuation;
}

float ANearshoreWash::SampleWaveSpeedCm(float XCm, float YCm, float TimeSeconds) const
{
	const float Now = SampleWaveHeightCm(XCm, YCm, TimeSeconds);
	const float Prev = SampleWaveHeightCm(XCm, YCm, TimeSeconds - SpeedSampleDt);
	return (Now - Prev) / SpeedSampleDt;
}

float ANearshoreWash::OceanSurfaceZCm(float XCm, float YCm, float TimeSeconds) const
{
	UWaterBodyComponent* Body = OceanBody.Get();
	const float OceanZ = Body ? Body->GetComponentLocation().Z : 0.f;
	return OceanZ + SampleWaveHeightCm(XCm, YCm, TimeSeconds);
}

float ANearshoreWash::InstantWaterlineYCm(float XCm, float TimeSeconds, float HintYCm) const
{
	const float Start = FMath::Clamp(HintYCm - 80.f, MinYCm, MaxYCm);
	float PrevY = Start;
	float PrevDepth = OceanSurfaceZCm(XCm, PrevY, TimeSeconds) - TerrainHeightCm(XCm, PrevY);
	if (PrevDepth < 0.f)
	{
		PrevY = MinYCm;
		PrevDepth = OceanSurfaceZCm(XCm, PrevY, TimeSeconds) - TerrainHeightCm(XCm, PrevY);
	}
	for (float Y = PrevY + 8.f; Y <= MaxYCm + 1.e-3f; Y += 8.f)
	{
		const float Depth = OceanSurfaceZCm(XCm, Y, TimeSeconds) - TerrainHeightCm(XCm, Y);
		if (PrevDepth >= 0.f && Depth < 0.f)
		{
			const float T = PrevDepth / (PrevDepth - Depth);
			return PrevY + T * (Y - PrevY);
		}
		PrevY = Y;
		PrevDepth = Depth;
	}
	return PrevDepth >= 0.f ? MaxYCm : ShoreYCm;
}

void ANearshoreWash::Smooth(TArray<float>& Values, int32 Radius) const
{
	if (Radius <= 0 || Values.Num() == 0)
	{
		return;
	}
	TArray<float> Next = Values;
	for (int32 I = 0; I < Values.Num(); ++I)
	{
		float Acc = 0.f;
		float Weight = 0.f;
		for (int32 K = -Radius; K <= Radius; ++K)
		{
			const int32 J = FMath::Clamp(I + K, 0, Values.Num() - 1);
			const float W = float(Radius + 1 - FMath::Abs(K));
			Acc += Values[J] * W;
			Weight += W;
		}
		Next[I] = Acc / Weight;
	}
	Values = MoveTemp(Next);
}

void ANearshoreWash::ResetWash()
{
	EnsureResources();
	FindOcean();
	CacheWaveSummary();
	MeanLineYCm = 0.f;
	MeanFrontYCm = 0.f;
	for (int32 I = 0; I < Width; ++I)
	{
		const float XCm = MinXCm + (float(I) + 0.5f) * CellCm;
		LineYCm[I] = InstantWaterlineYCm(XCm, 0.f, ShoreYCm);
		FrontYCm[I] = LineYCm[I];
		PrevFrontYCm[I] = FrontYCm[I];
		MeanLineYCm += LineYCm[I];
		MeanFrontYCm += FrontYCm[I];
	}
	if (Width > 0)
	{
		MeanLineYCm /= float(Width);
		MeanFrontYCm /= float(Width);
	}
	for (float& Wet : Wetness)
	{
		Wet = 0.f;
	}
	LastSampleTime = 0.f;
	bHasState = true;
	bHasStepped = false;
}

void ANearshoreWash::Integrate(float DeltaSeconds, float SampleTime)
{
	const float Dt = FMath::Clamp(DeltaSeconds, 0.f, MaxIntegrateDt);
	TArray<float> Target;
	TArray<float> NewLine;
	Target.SetNumUninitialized(Width);
	NewLine.SetNumUninitialized(Width);

	float HeightAcc = 0.f;
	for (int32 I = 0; I < Width; ++I)
	{
		const float XCm = MinXCm + (float(I) + 0.5f) * CellCm;
		const float Hint = bHasState ? LineYCm[I] : ShoreYCm;
		NewLine[I] = InstantWaterlineYCm(XCm, SampleTime, Hint);
		// Incoming energy is sampled offshore so nearshore wave attenuation
		// does not flatten the wash. Waterline still uses the local surface.
		const float SampleY = ShoreYCm - 1000.f;
		const float WaveH = SampleWaveHeightCm(XCm, SampleY, SampleTime);
		const float WaveSpeed = SampleWaveSpeedCm(XCm, SampleY, SampleTime);
		HeightAcc += WaveH;
		const float RunupCm = RunupGain * FMath::Max(WaveH, 0.f) / FMath::Max(BeachSlope, 0.02f);
		const float PushCm = 18.f * SmoothStep(0.f, 12.f, WaveSpeed);
		Target[I] = NewLine[I] + RunupCm + PushCm;
	}
	DominantWaveHeightCm = Width > 0 ? HeightAcc / float(Width) : 0.f;
	Smooth(NewLine, LineSmooth);
	Smooth(Target, FrontSmooth);

	float FrontAcc = 0.f;
	float LineAcc = 0.f;
	for (int32 I = 0; I < Width; ++I)
	{
		PrevFrontYCm[I] = FrontYCm[I];
		LineYCm[I] = FMath::Clamp(NewLine[I], MinYCm, MaxYCm);
		const float Goal = FMath::Clamp(Target[I], LineYCm[I], MaxYCm);
		if (Dt > 0.f)
		{
			if (Goal > FrontYCm[I])
			{
				FrontYCm[I] = FMath::Min(Goal, FrontYCm[I] + AdvanceCmPerSec * Dt);
			}
			else
			{
				FrontYCm[I] = FMath::Max(Goal, FrontYCm[I] - DrainCmPerSec * Dt);
			}
		}
		else if (!bHasState)
		{
			FrontYCm[I] = Goal;
		}
		FrontYCm[I] = FMath::Clamp(FrontYCm[I], LineYCm[I] + MinFilmCm, MaxYCm);
		FrontAcc += FrontYCm[I];
		LineAcc += LineYCm[I];
	}
	MeanFrontYCm = Width > 0 ? FrontAcc / float(Width) : ShoreYCm;
	MeanLineYCm = Width > 0 ? LineAcc / float(Width) : ShoreYCm;

	const float Dry = Dt > 0.f ? FMath::Exp(-Dt / FMath::Max(DryTauSeconds, 0.2f)) : 1.f;
	for (int32 J = 0; J < Height; ++J)
	{
		const float YCm = MinYCm + (float(J) + 0.5f) * CellCm;
		for (int32 I = 0; I < Width; ++I)
		{
			const int32 Index = J * Width + I;
			const float Line = LineYCm[I];
			const float Front = FrontYCm[I];
			if (YCm <= Front && YCm >= Line - 40.f)
			{
				Wetness[Index] = 1.f;
			}
			else if (YCm <= Front + WetFadeCm && YCm > Front)
			{
				const float Edge = 1.f - (YCm - Front) / WetFadeCm;
				Wetness[Index] = FMath::Max(Wetness[Index] * Dry, Edge);
			}
			else
			{
				Wetness[Index] *= Dry;
			}
		}
	}
	bHasState = true;
	bHasStepped = true;
	LastSampleTime = SampleTime;
}

void ANearshoreWash::UploadState()
{
	if (!StateTexture)
	{
		return;
	}
	for (int32 J = 0; J < Height; ++J)
	{
		const float YCm = MinYCm + (float(J) + 0.5f) * CellCm;
		for (int32 I = 0; I < Width; ++I)
		{
			const int32 Index = J * Width + I;
			const float Line = LineYCm[I];
			const float Front = FrontYCm[I];
			const float Cover = (YCm >= Line - 50.f && YCm <= Front) ? 1.f : 0.f;
			Pixels[Index] = FLinearColor(Front, Line, Wetness[Index], Cover);
		}
	}
	FWashUpload* Payload = new FWashUpload();
	Payload->Region = FUpdateTextureRegion2D(0, 0, 0, 0, Width, Height);
	Payload->Bytes = Pixels;
	StateTexture->UpdateTextureRegions(0, 1, &Payload->Region, Width * sizeof(FFloat16Color),
		sizeof(FFloat16Color), reinterpret_cast<uint8*>(Payload->Bytes.GetData()),
		[Payload](uint8*, const FUpdateTextureRegion2D*)
		{
			delete Payload;
		});
}

void ANearshoreWash::PublishMaterials()
{
	const FLinearColor Rect(MinXCm, MinYCm, 1.f / (MaxXCm - MinXCm), 1.f / (MaxYCm - MinYCm));
	auto Bind = [&](UMaterialInstanceDynamic* MID)
	{
		if (!MID)
		{
			return;
		}
		MID->SetVectorParameterValue(TEXT("WashRect"), Rect);
		MID->SetScalarParameterValue(TEXT("DebugMode"), DebugMode);
		MID->SetScalarParameterValue(TEXT("WaterTime"), WaterTimeSeconds);
		MID->SetScalarParameterValue(TEXT("MeanFrontY"), MeanFrontYCm);
		MID->SetScalarParameterValue(TEXT("MeanLineY"), MeanLineYCm);
		MID->SetVectorParameterValue(TEXT("WaveDir"), FLinearColor(DominantDirection.X, DominantDirection.Y, 0.f, 0.f));
		if (StateTexture)
		{
			MID->SetTextureParameterValue(TEXT("WashState"), StateTexture);
		}
	};
	Bind(SheetMID);
	Bind(SandMID);
	if (SheetMID)
	{
		SheetMID->SetScalarParameterValue(TEXT("SheetAmount"), SheetAmount);
	}
	if (SandMID)
	{
		SandMID->SetScalarParameterValue(TEXT("WetAmount"), WetAmount);
		SandMID->SetScalarParameterValue(TEXT("SheetAmount"), SheetAmount);
	}
	if (SheetMesh)
	{
		SheetMesh->SetVisibility(false);
	}
}

void ANearshoreWash::DecayWetnessForSkippedTime(float SkippedSeconds)
{
	if (SkippedSeconds <= TimeEpsilon || Wetness.Num() == 0)
	{
		return;
	}
	const float Dry = FMath::Exp(-SkippedSeconds / FMath::Max(DryTauSeconds, 0.2f));
	for (int32 J = 0; J < Height; ++J)
	{
		const float YCm = MinYCm + (float(J) + 0.5f) * CellCm;
		for (int32 I = 0; I < Width; ++I)
		{
			const int32 Index = J * Width + I;
			const float Line = LineYCm[I];
			const float Front = FrontYCm[I];
			if (YCm <= Front && YCm >= Line - 40.f)
			{
				Wetness[Index] = 1.f;
			}
			else
			{
				Wetness[Index] *= Dry;
			}
		}
	}
}

void ANearshoreWash::RecoverToTime(float SampleTime)
{
	const float PreviousTime = LastSampleTime;
	const float Elapsed = SampleTime - PreviousTime;
	if (Elapsed < -1.e-3f)
	{
		// Clock reset or OverrideWavesTime moving backwards. Keep the last
		// front and wetness, then re-anchor the waterline to the new phase.
		Integrate(0.f, SampleTime);
		return;
	}

	const float Forward = FMath::Max(Elapsed, 0.f);
	Integrate(Forward, SampleTime);
	if (Forward > MaxIntegrateDt)
	{
		DecayWetnessForSkippedTime(Forward - MaxIntegrateDt);
	}
}

void ANearshoreWash::ResimulateToTime(float TargetTimeSeconds)
{
	// Explicit capture/tool path only. StepWash must never call this.
	ResetWash();
	const float Target = FMath::Max(TargetTimeSeconds, 0.f);
	float Time = 0.f;
	while (Time + ResimStep < Target)
	{
		Time += ResimStep;
		Integrate(ResimStep, Time);
	}
	if (Target > Time)
	{
		Integrate(Target - Time, Target);
	}
	else
	{
		Integrate(0.f, 0.f);
	}
	WaterTimeSeconds = Target;
	UploadState();
	PublishMaterials();
}

void ANearshoreWash::StepWash(float DeltaSeconds)
{
	const double Start = FPlatformTime::Seconds();
	if (!SandMID)
	{
		BindMaterials();
	}
	EnsureResources();
	FindOcean();
	CacheWaveSummary();

	float SampleTime = 0.f;
	if (UWorld* World = GetWorld())
	{
		if (UWaterSubsystem* Water = World->GetSubsystem<UWaterSubsystem>())
		{
			SampleTime = Water->GetWaterTimeSeconds();
		}
	}
	WaterTimeSeconds = SampleTime;

	if (bFreezeWash && bHasStepped)
	{
		PublishMaterials();
		WashUpdateMs = float((FPlatformTime::Seconds() - Start) * 1000.0);
		return;
	}

	if (!bHasState)
	{
		ResetWash();
	}

	if (FMath::Abs(SampleTime - LastSampleTime) > TimeEpsilon)
	{
		RecoverToTime(SampleTime);
		UploadState();
		PublishMaterials();
	}
	else
	{
		PublishMaterials();
	}
	WashUpdateMs = float((FPlatformTime::Seconds() - Start) * 1000.0);
}

void ANearshoreWash::BeginDestroy()
{
	if (StateTexture && bTextureRooted)
	{
		StateTexture->RemoveFromRoot();
		StateTexture = nullptr;
		bTextureRooted = false;
	}
	Super::BeginDestroy();
}
