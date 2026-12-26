#pragma once

#include "CoreMinimal.h"

/** One gentle analytical wave. Direction is degrees from +X toward +Y. */
struct FStylisedWave
{
	float AmplitudeCm = 0.f;
	float WavelengthM = 1.f;
	float PeriodSeconds = 1.f;
	float DirectionDegrees = 0.f;
	float PhaseDegrees = 0.f;
};

struct FStylisedWaveSample
{
	float HeightCm = 0.f;
	FVector Normal = FVector::UpVector;
};

namespace StylisedWaves
{
	inline constexpr int32 NumWaves = 4;

	inline void DefaultProfile(FStylisedWave OutWaves[NumWaves])
	{
		OutWaves[0] = {13.f, 18.0f, 3.60f, 18.f, 0.f};
		OutWaves[1] = {7.f, 11.0f, 2.80f, -28.f, 73.f};
		OutWaves[2] = {4.f, 7.0f, 2.30f, 62.f, 157.f};
		OutWaves[3] = {1.6f, 4.2f, 1.80f, -50.f, 241.f};
	}

	inline void Pack(const FStylisedWave& Wave, double TimeSeconds, FLinearColor& OutPacked, float& OutOmega)
	{
		const float Amplitude = FMath::Max(Wave.AmplitudeCm, 0.f);
		const float K = 2.f * UE_PI / (100.f * FMath::Max(1.f, Wave.WavelengthM));
		const float Direction = FMath::DegreesToRadians(Wave.DirectionDegrees);
		OutOmega = 2.f * UE_PI / FMath::Max(0.2f, Wave.PeriodSeconds);
		const double Angle = FMath::DegreesToRadians(double(Wave.PhaseDegrees)) - OutOmega * TimeSeconds;
		OutPacked = FLinearColor(
			K * FMath::Cos(Direction),
			K * FMath::Sin(Direction),
			Amplitude,
			float(FMath::Fmod(Angle, 2.0 * UE_DOUBLE_PI)));
	}

	inline FStylisedWaveSample Sample(const FLinearColor Packed[NumWaves], const FVector2D& WorldXYCm)
	{
		FStylisedWaveSample Sample;
		FVector2D Slope = FVector2D::ZeroVector;
		for (int32 Index = 0; Index < NumWaves; ++Index)
		{
			const FLinearColor& Wave = Packed[Index];
			const FVector2D K(Wave.R, Wave.G);
			float Sine = 0.f;
			float Cosine = 0.f;
			FMath::SinCos(&Sine, &Cosine, FVector2D::DotProduct(K, WorldXYCm) + Wave.A);
			Sample.HeightCm += Wave.B * Sine;
			Slope += K * (Wave.B * Cosine);
		}
		Sample.Normal = FVector(-Slope.X, -Slope.Y, 1.f).GetSafeNormal();
		return Sample;
	}
}
