#include "SailorMeshBuilder.h"

#include "ProceduralMeshComponent.h"

namespace SailorPalette
{
	static const FLinearColor Skin(0.84f, 0.60f, 0.44f);
	static const FLinearColor SkinShade(0.72f, 0.48f, 0.34f);
	static const FLinearColor Hair(0.18f, 0.11f, 0.07f);
	static const FLinearColor Shirt(0.90f, 0.84f, 0.70f);
	static const FLinearColor Navy(0.14f, 0.22f, 0.36f);
	static const FLinearColor Kerchief(0.68f, 0.18f, 0.16f);
	static const FLinearColor Trousers(0.16f, 0.22f, 0.34f);
	static const FLinearColor Boot(0.32f, 0.19f, 0.11f);
	static const FLinearColor BootSole(0.12f, 0.08f, 0.06f);
	static const FLinearColor Belt(0.28f, 0.16f, 0.09f);
	static const FLinearColor Buckle(0.74f, 0.58f, 0.28f);
	static const FLinearColor EyeWhite(0.95f, 0.93f, 0.88f);
	static const FLinearColor Iris(0.22f, 0.34f, 0.30f);
	static const FLinearColor Pupil(0.05f, 0.04f, 0.04f);
	static const FLinearColor Mouth(0.54f, 0.28f, 0.24f);
	static const FLinearColor CapBand(0.88f, 0.82f, 0.68f);
}

struct FSailorRing
{
	FVector Center = FVector::ZeroVector;
	FVector AxisU = FVector::YAxisVector;
	FVector AxisV = FVector::XAxisVector;
	TArray<float> RadiusU;
	TArray<float> RadiusV;
};

static FVector SafeNormal(const FVector& Value, const FVector& Fallback)
{
	const FVector Normal = Value.GetSafeNormal();
	return Normal.IsNearlyZero() ? Fallback : Normal;
}

static void MakeFrame(const FVector& Tangent, FVector& OutU, FVector& OutV)
{
	const FVector T = SafeNormal(Tangent, FVector::ZAxisVector);
	FVector U = FVector::CrossProduct(T, FVector::XAxisVector);
	if (U.SizeSquared() < 0.01f)
	{
		U = FVector::CrossProduct(T, FVector::YAxisVector);
	}
	OutU = U.GetSafeNormal();
	OutV = FVector::CrossProduct(OutU, T).GetSafeNormal();
}

static FSailorRing MakeShapedRing(
	const FVector& Center,
	const FVector& AxisU,
	const FVector& AxisV,
	int32 Sides,
	float RadiusU,
	float RadiusV,
	float FrontScale = 1.0f,
	float BackScale = 1.0f,
	float SideScale = 1.0f)
{
	FSailorRing Ring;
	Ring.Center = Center;
	Ring.AxisU = SafeNormal(AxisU, FVector::YAxisVector);
	Ring.AxisV = SafeNormal(AxisV, FVector::XAxisVector);
	Ring.RadiusU.SetNum(Sides);
	Ring.RadiusV.SetNum(Sides);
	for (int32 Side = 0; Side < Sides; ++Side)
	{
		const float Angle = 2.0f * PI * static_cast<float>(Side) / static_cast<float>(Sides);
		const float Front = FMath::Max(0.0f, FMath::Cos(Angle));
		const float Back = FMath::Max(0.0f, -FMath::Cos(Angle));
		const float SideWeight = FMath::Abs(FMath::Sin(Angle));
		const float Shape = 1.0f + (FrontScale - 1.0f) * Front + (BackScale - 1.0f) * Back + (SideScale - 1.0f) * SideWeight;
		Ring.RadiusU[Side] = RadiusU * FMath::Lerp(1.0f, Shape, 0.35f + 0.65f * SideWeight);
		Ring.RadiusV[Side] = RadiusV * Shape;
	}
	return Ring;
}

static FSailorRing MakeVerticalRing(
	const FVector& Center,
	int32 Sides,
	float HalfWidth,
	float HalfDepth,
	float FrontScale = 1.0f,
	float BackScale = 1.0f,
	float SideScale = 1.0f)
{
	return MakeShapedRing(Center, FVector::YAxisVector, FVector::XAxisVector, Sides, HalfWidth, HalfDepth, FrontScale, BackScale, SideScale);
}

static void ApplyFolds(FSailorRing& Ring, float Amplitude, float FoldCount, float Phase)
{
	const int32 Sides = Ring.RadiusU.Num();
	for (int32 Side = 0; Side < Sides; ++Side)
	{
		const float Angle = 2.0f * PI * static_cast<float>(Side) / static_cast<float>(Sides);
		const float Fold = 1.0f + Amplitude * FMath::Sin(Angle * FoldCount + Phase);
		Ring.RadiusU[Side] *= Fold;
		Ring.RadiusV[Side] *= 1.0f + (Fold - 1.0f) * 0.7f;
	}
}

static FSailorRing MakeFoldedVerticalRing(
	const FVector& Center,
	int32 Sides,
	float HalfWidth,
	float HalfDepth,
	float FrontScale,
	float BackScale,
	float SideScale,
	float FoldAmp,
	float FoldCount,
	float Phase)
{
	FSailorRing Ring = MakeVerticalRing(Center, Sides, HalfWidth, HalfDepth, FrontScale, BackScale, SideScale);
	ApplyFolds(Ring, FoldAmp, FoldCount, Phase);
	return Ring;
}

static FSailorRing MakeHangingRing(
	const FVector& Center,
	int32 Sides,
	float HalfWidth,
	float HalfThickness,
	float FoldAmp = 0.0f,
	float FoldCount = 2.0f,
	float Phase = 0.0f)
{
	FSailorRing Ring = MakeShapedRing(Center, FVector::YAxisVector, FVector::ZAxisVector, Sides, HalfWidth, HalfThickness);
	if (FoldAmp > 0.0f)
	{
		ApplyFolds(Ring, FoldAmp, FoldCount, Phase);
	}
	return Ring;
}

static FVector RingPoint(const FSailorRing& Ring, int32 Side)
{
	const int32 Sides = Ring.RadiusU.Num();
	const float Angle = 2.0f * PI * static_cast<float>(Side) / static_cast<float>(Sides);
	return Ring.Center
		+ Ring.AxisU * (FMath::Sin(Angle) * Ring.RadiusU[Side])
		+ Ring.AxisV * (FMath::Cos(Angle) * Ring.RadiusV[Side]);
}

static void AddVertex(FSailorMeshData& Mesh, const FVector& Position, const FVector& Normal, const FVector2D& UV, const FLinearColor& Color)
{
	Mesh.Positions.Add(Position);
	Mesh.Normals.Add(Normal);
	Mesh.UVs.Add(UV);
	Mesh.Colors.Add(Color);
}

static void AddTriangle(FSailorMeshData& Mesh, int32 A, int32 B, int32 C)
{
	Mesh.Indices.Add(A);
	Mesh.Indices.Add(B);
	Mesh.Indices.Add(C);
}

static void LoftRings(FSailorMeshData& Mesh, const TArray<FSailorRing>& Rings, const FLinearColor& Color, bool bCapStart, bool bCapEnd)
{
	if (Rings.Num() < 2 || Rings[0].RadiusU.Num() < 3)
	{
		return;
	}

	const int32 Sides = Rings[0].RadiusU.Num();
	const int32 Base = Mesh.Positions.Num();
	for (int32 RingIndex = 0; RingIndex < Rings.Num(); ++RingIndex)
	{
		const FSailorRing& Ring = Rings[RingIndex];
		const float V = static_cast<float>(RingIndex) / static_cast<float>(Rings.Num() - 1);
		for (int32 Side = 0; Side < Sides; ++Side)
		{
			const float U = static_cast<float>(Side) / static_cast<float>(Sides);
			AddVertex(Mesh, RingPoint(Ring, Side), FVector::ZAxisVector, FVector2D(U, V), Color);
		}
	}

	for (int32 RingIndex = 0; RingIndex < Rings.Num() - 1; ++RingIndex)
	{
		for (int32 Side = 0; Side < Sides; ++Side)
		{
			const int32 Next = (Side + 1) % Sides;
			const int32 I0 = Base + RingIndex * Sides + Side;
			const int32 I1 = Base + RingIndex * Sides + Next;
			const int32 I2 = Base + (RingIndex + 1) * Sides + Next;
			const int32 I3 = Base + (RingIndex + 1) * Sides + Side;
			AddTriangle(Mesh, I0, I1, I2);
			AddTriangle(Mesh, I0, I2, I3);
		}
	}

	auto CapRing = [&](int32 RingIndex, bool bStart)
	{
		const FSailorRing& Ring = Rings[RingIndex];
		const int32 CenterIndex = Mesh.Positions.Num();
		AddVertex(Mesh, Ring.Center, FVector::ZAxisVector, FVector2D(0.5f, 0.5f), Color);
		const int32 RingBase = Mesh.Positions.Num();
		for (int32 Side = 0; Side < Sides; ++Side)
		{
			AddVertex(Mesh, RingPoint(Ring, Side), FVector::ZAxisVector, FVector2D(0.5f, 0.5f), Color);
		}
		for (int32 Side = 0; Side < Sides; ++Side)
		{
			const int32 Next = (Side + 1) % Sides;
			if (bStart)
			{
				AddTriangle(Mesh, CenterIndex, RingBase + Side, RingBase + Next);
			}
			else
			{
				AddTriangle(Mesh, CenterIndex, RingBase + Next, RingBase + Side);
			}
		}
	};

	if (bCapStart)
	{
		CapRing(0, true);
	}
	if (bCapEnd)
	{
		CapRing(Rings.Num() - 1, false);
	}
}

static TArray<FSailorRing> LoftAlongPath(
	const TArray<FVector>& Path,
	const TArray<float>& RadiusU,
	const TArray<float>& RadiusV,
	int32 Sides,
	float FrontScale = 1.0f,
	float BackScale = 1.0f)
{
	TArray<FSailorRing> Rings;
	for (int32 Index = 0; Index < Path.Num(); ++Index)
	{
		FVector Tangent;
		if (Index == 0)
		{
			Tangent = Path[1] - Path[0];
		}
		else if (Index == Path.Num() - 1)
		{
			Tangent = Path[Index] - Path[Index - 1];
		}
		else
		{
			Tangent = Path[Index + 1] - Path[Index - 1];
		}
		FVector U, V;
		MakeFrame(Tangent, U, V);
		Rings.Add(MakeShapedRing(Path[Index], U, V, Sides, RadiusU[Index], RadiusV[Index], FrontScale, BackScale));
	}
	return Rings;
}

static void AddEllipsoid(
	FSailorMeshData& Mesh,
	const FVector& Center,
	const FVector& Radii,
	int32 Sides,
	int32 Stacks,
	const FLinearColor& Color,
	const FVector& Forward = FVector::XAxisVector)
{
	TArray<FSailorRing> Rings;
	FVector U, V;
	MakeFrame(FVector::ZAxisVector, U, V);
	if (!Forward.IsNearlyZero())
	{
		V = SafeNormal(FVector(Forward.X, Forward.Y, 0.0f), FVector::XAxisVector);
		U = SafeNormal(FVector::CrossProduct(FVector::ZAxisVector, V), FVector::YAxisVector);
	}
	for (int32 Stack = 0; Stack <= Stacks; ++Stack)
	{
		const float T = static_cast<float>(Stack) / static_cast<float>(Stacks);
		const float Phi = PI * T;
		const float RingRadius = FMath::Sin(Phi);
		const float Z = FMath::Cos(Phi);
		Rings.Add(MakeShapedRing(
			Center + FVector(0.0f, 0.0f, Z * Radii.Z),
			U,
			V,
			Sides,
			Radii.Y * RingRadius,
			Radii.X * RingRadius));
	}
	LoftRings(Mesh, Rings, Color, false, false);
}

static void AddOrientedBox(
	FSailorMeshData& Mesh,
	const FVector& Center,
	const FVector& Extent,
	const FLinearColor& Color)
{
	const FVector Min = Center - Extent;
	const FVector Max = Center + Extent;
	const FVector Corners[8] = {
		{Min.X, Min.Y, Min.Z}, {Max.X, Min.Y, Min.Z}, {Max.X, Max.Y, Min.Z}, {Min.X, Max.Y, Min.Z},
		{Min.X, Min.Y, Max.Z}, {Max.X, Min.Y, Max.Z}, {Max.X, Max.Y, Max.Z}, {Min.X, Max.Y, Max.Z}
	};
	const int32 Faces[6][4] = {
		{0, 1, 2, 3}, {4, 7, 6, 5}, {0, 4, 5, 1}, {1, 5, 6, 2}, {2, 6, 7, 3}, {3, 7, 4, 0}
	};
	for (int32 Face = 0; Face < 6; ++Face)
	{
		const int32 Base = Mesh.Positions.Num();
		for (int32 Corner = 0; Corner < 4; ++Corner)
		{
			AddVertex(Mesh, Corners[Faces[Face][Corner]], FVector::ZAxisVector, FVector2D(0.0f, 0.0f), Color);
		}
		AddTriangle(Mesh, Base, Base + 2, Base + 1);
		AddTriangle(Mesh, Base, Base + 3, Base + 2);
	}
}

void FSailorMeshData::Append(const FSailorMeshData& Other)
{
	const int32 Base = Positions.Num();
	Positions.Append(Other.Positions);
	Normals.Append(Other.Normals);
	UVs.Append(Other.UVs);
	Colors.Append(Other.Colors);
	for (const int32 Index : Other.Indices)
	{
		Indices.Add(Base + Index);
	}
}

void FSailorMeshData::RecalculateSmoothNormals()
{
	Normals.Init(FVector::ZeroVector, Positions.Num());
	for (int32 Index = 0; Index + 2 < Indices.Num(); Index += 3)
	{
		const int32 A = Indices[Index];
		const int32 B = Indices[Index + 1];
		const int32 C = Indices[Index + 2];
		const FVector FaceNormal = FVector::CrossProduct(Positions[B] - Positions[A], Positions[C] - Positions[A]);
		Normals[A] += FaceNormal;
		Normals[B] += FaceNormal;
		Normals[C] += FaceNormal;
	}
	for (FVector& Normal : Normals)
	{
		Normal = SafeNormal(Normal, FVector::ZAxisVector);
	}
}

int32 FSailorBuildResult::TriangleCount() const
{
	return Body.TriangleCount() + Head.TriangleCount() + Shirt.TriangleCount()
		+ Trousers.TriangleCount() + Boots.TriangleCount() + Belt.TriangleCount()
		+ Accessories.TriangleCount();
}

static void BuildBody(FSailorMeshData& Mesh)
{
	const int32 Sides = 14;
	TArray<FSailorRing> Torso;
	struct FStation { float Z; float X; float U; float V; float Front; float Back; float Side; };
	const FStation Stations[] = {
		{56.0f, 0.2f, 17.8f, 13.2f, 1.02f, 1.14f, 1.10f},
		{64.0f, 0.4f, 16.6f, 12.6f, 1.04f, 1.08f, 1.04f},
		{72.0f, 0.6f, 14.2f, 11.2f, 1.10f, 1.00f, 0.94f},
		{82.0f, 1.2f, 17.4f, 13.4f, 1.18f, 0.98f, 1.06f},
		{92.0f, 1.8f, 20.6f, 14.8f, 1.20f, 0.96f, 1.12f},
		{100.0f, 1.2f, 23.0f, 14.2f, 1.08f, 1.00f, 1.22f},
		{104.5f, 0.8f, 16.4f, 11.4f, 1.04f, 1.02f, 1.08f},
		{108.0f, 1.0f, 9.2f, 8.4f, 1.06f, 0.96f, 1.00f}
	};
	for (const FStation& Station : Stations)
	{
		Torso.Add(MakeVerticalRing(FVector(Station.X, 0.0f, Station.Z), Sides, Station.U, Station.V, Station.Front, Station.Back, Station.Side));
	}
	LoftRings(Mesh, Torso, SailorPalette::Skin, true, false);

	TArray<FSailorRing> Neck;
	Neck.Add(MakeVerticalRing(FVector(1.4f, 0.0f, 107.2f), 10, 7.6f, 7.0f, 1.08f, 0.94f));
	Neck.Add(MakeVerticalRing(FVector(1.8f, 0.0f, 111.0f), 10, 7.0f, 6.6f, 1.10f, 0.92f));
	Neck.Add(MakeVerticalRing(FVector(2.2f, 0.0f, 114.6f), 10, 7.2f, 6.8f, 1.06f, 0.94f));
	LoftRings(Mesh, Neck, SailorPalette::Skin, false, false);

	for (const float Side : {-1.0f, 1.0f})
	{
		const TArray<FVector> ArmPath = {
			FVector(1.0f, Side * 22.8f, 101.6f),
			FVector(2.2f, Side * 27.4f, 93.0f),
			FVector(3.4f, Side * 29.2f, 84.0f),
			FVector(4.4f, Side * 28.6f, 75.5f),
			FVector(5.2f, Side * 27.2f, 68.4f)
		};
		const TArray<float> ArmU = {7.4f, 6.8f, 6.0f, 5.4f, 4.8f};
		const TArray<float> ArmV = {6.8f, 6.2f, 5.6f, 5.0f, 4.4f};
		LoftRings(Mesh, LoftAlongPath(ArmPath, ArmU, ArmV, 8, 1.08f, 0.92f), SailorPalette::Skin, true, false);

		const TArray<FVector> LegPath = {
			FVector(0.4f, Side * 9.6f, 60.0f),
			FVector(0.8f, Side * 10.6f, 48.0f),
			FVector(1.2f, Side * 11.0f, 36.0f),
			FVector(1.4f, Side * 10.8f, 26.0f),
			FVector(1.2f, Side * 10.4f, 18.0f),
			FVector(0.8f, Side * 10.0f, 12.5f)
		};
		const TArray<float> LegU = {9.6f, 9.0f, 7.8f, 7.2f, 6.4f, 5.8f};
		const TArray<float> LegV = {10.0f, 9.4f, 8.0f, 7.4f, 6.6f, 6.0f};
		LoftRings(Mesh, LoftAlongPath(LegPath, LegU, LegV, 8, 1.06f, 0.96f), SailorPalette::Skin, true, false);

		const float HandY = Side * 27.0f;
		TArray<FSailorRing> Wrist;
		Wrist.Add(MakeVerticalRing(FVector(5.2f, HandY, 69.6f), 8, 4.6f, 4.0f, 1.04f, 0.96f));
		Wrist.Add(MakeVerticalRing(FVector(5.6f, HandY, 66.6f), 8, 4.4f, 3.5f, 1.08f, 0.92f));
		LoftRings(Mesh, Wrist, SailorPalette::Skin, false, false);

		TArray<FSailorRing> Palm;
		Palm.Add(MakeVerticalRing(FVector(5.8f, HandY, 66.0f), 8, 4.2f, 2.6f, 1.10f, 0.88f, 1.08f));
		Palm.Add(MakeVerticalRing(FVector(6.6f, HandY, 61.4f), 8, 6.2f, 2.4f, 1.14f, 0.86f, 1.10f));
		Palm.Add(MakeVerticalRing(FVector(7.0f, HandY, 57.0f), 8, 6.4f, 2.2f, 1.12f, 0.86f, 1.08f));
		Palm.Add(MakeVerticalRing(FVector(6.8f, HandY, 53.6f), 8, 5.6f, 2.0f, 1.06f, 0.90f));
		LoftRings(Mesh, Palm, SailorPalette::Skin, false, true);

		const float FingerY[] = {-3.8f, -1.3f, 1.3f, 3.7f};
		const float FingerLen[] = {7.8f, 8.8f, 8.2f, 6.8f};
		for (int32 Finger = 0; Finger < 4; ++Finger)
		{
			const float Y = HandY + FingerY[Finger];
			const TArray<FVector> FingerPath = {
				FVector(7.0f, Y, 53.8f),
				FVector(7.8f, Y + Side * 0.15f, 53.8f - FingerLen[Finger] * 0.38f),
				FVector(8.4f, Y + Side * 0.25f, 53.8f - FingerLen[Finger] * 0.74f),
				FVector(8.2f, Y + Side * 0.2f, 53.8f - FingerLen[Finger])
			};
			const TArray<float> FingerU = {1.42f, 1.28f, 1.12f, 0.88f};
			const TArray<float> FingerV = {1.18f, 1.08f, 0.96f, 0.76f};
			LoftRings(Mesh, LoftAlongPath(FingerPath, FingerU, FingerV, 6), SailorPalette::Skin, true, true);
		}

		const TArray<FVector> ThumbPath = {
			FVector(6.8f, HandY - Side * 4.4f, 62.2f),
			FVector(8.6f, HandY - Side * 6.4f, 59.4f),
			FVector(9.8f, HandY - Side * 7.2f, 56.4f),
			FVector(10.2f, HandY - Side * 7.4f, 54.0f)
		};
		const TArray<float> ThumbU = {1.85f, 1.55f, 1.28f, 1.02f};
		const TArray<float> ThumbV = {1.55f, 1.32f, 1.10f, 0.88f};
		LoftRings(Mesh, LoftAlongPath(ThumbPath, ThumbU, ThumbV, 6), SailorPalette::Skin, true, true);
	}
}

static void BuildHead(FSailorMeshData& Mesh)
{
	const int32 Sides = 14;
	TArray<FSailorRing> Skull;
	struct FHeadStation { float Z; float X; float U; float V; float Front; float Back; float Side; };
	const FHeadStation Stations[] = {
		{112.2f, 3.8f, 8.0f, 8.8f, 1.28f, 0.82f, 0.96f},
		{116.0f, 4.2f, 11.0f, 11.0f, 1.30f, 0.84f, 1.06f},
		{120.4f, 4.2f, 13.2f, 12.4f, 1.26f, 0.90f, 1.14f},
		{125.4f, 3.6f, 14.4f, 13.2f, 1.16f, 0.98f, 1.16f},
		{130.8f, 3.0f, 15.2f, 13.6f, 1.08f, 1.04f, 1.14f},
		{136.2f, 2.2f, 15.0f, 13.2f, 1.00f, 1.08f, 1.10f},
		{141.4f, 1.4f, 13.4f, 12.0f, 0.96f, 1.08f, 1.04f},
		{146.0f, 0.8f, 9.6f, 9.0f, 0.96f, 1.04f, 1.00f},
		{149.6f, 0.6f, 4.6f, 4.4f, 1.00f, 1.00f, 1.00f}
	};
	for (const FHeadStation& Station : Stations)
	{
		Skull.Add(MakeVerticalRing(FVector(Station.X, 0.0f, Station.Z), Sides, Station.U, Station.V, Station.Front, Station.Back, Station.Side));
	}
	LoftRings(Mesh, Skull, SailorPalette::Skin, true, true);

	TArray<FSailorRing> Nose;
	Nose.Add(MakeShapedRing(FVector(16.8f, 0.0f, 132.6f), FVector::YAxisVector, FVector::ZAxisVector, 7, 1.5f, 1.7f));
	Nose.Add(MakeShapedRing(FVector(19.6f, 0.0f, 130.2f), FVector::YAxisVector, FVector::ZAxisVector, 7, 1.8f, 2.2f, 1.14f, 0.84f));
	Nose.Add(MakeShapedRing(FVector(21.6f, 0.0f, 127.6f), FVector::YAxisVector, FVector::ZAxisVector, 7, 1.7f, 1.8f, 1.10f, 0.88f));
	Nose.Add(MakeShapedRing(FVector(20.4f, 0.0f, 125.4f), FVector::YAxisVector, FVector::ZAxisVector, 7, 1.3f, 1.3f));
	LoftRings(Mesh, Nose, SailorPalette::SkinShade, true, true);

	for (const float Side : {-1.0f, 1.0f})
	{
		AddEllipsoid(Mesh, FVector(2.6f, Side * 15.2f, 130.2f), FVector(2.4f, 3.4f, 4.8f), 8, 6, SailorPalette::SkinShade);

		AddEllipsoid(Mesh, FVector(17.4f, Side * 5.5f, 133.4f), FVector(2.05f, 3.20f, 2.70f), 10, 7, SailorPalette::EyeWhite, FVector::XAxisVector);
		AddEllipsoid(Mesh, FVector(19.0f, Side * 5.5f, 133.2f), FVector(0.95f, 1.62f, 1.62f), 8, 6, SailorPalette::Iris, FVector::XAxisVector);
		AddEllipsoid(Mesh, FVector(19.6f, Side * 5.5f, 133.2f), FVector(0.44f, 0.74f, 0.74f), 6, 4, SailorPalette::Pupil, FVector::XAxisVector);

		TArray<FSailorRing> Brow;
		Brow.Add(MakeShapedRing(FVector(17.0f, Side * 3.0f, 136.8f), FVector::YAxisVector, FVector::XAxisVector, 6, 0.84f, 0.60f));
		Brow.Add(MakeShapedRing(FVector(17.8f, Side * 5.6f, 137.4f), FVector::YAxisVector, FVector::XAxisVector, 6, 1.08f, 0.68f));
		Brow.Add(MakeShapedRing(FVector(16.8f, Side * 8.0f, 136.6f), FVector::YAxisVector, FVector::XAxisVector, 6, 0.72f, 0.50f));
		LoftRings(Mesh, Brow, SailorPalette::Hair, true, true);
	}

	TArray<FSailorRing> Mouth;
	Mouth.Add(MakeShapedRing(FVector(19.8f, -4.8f, 122.2f), FVector::ZAxisVector, FVector::XAxisVector, 6, 0.55f, 0.64f));
	Mouth.Add(MakeShapedRing(FVector(21.2f, 0.0f, 121.2f), FVector::ZAxisVector, FVector::XAxisVector, 6, 0.66f, 0.74f));
	Mouth.Add(MakeShapedRing(FVector(19.8f, 4.8f, 122.2f), FVector::ZAxisVector, FVector::XAxisVector, 6, 0.55f, 0.64f));
	LoftRings(Mesh, Mouth, SailorPalette::Mouth, true, true);

	TArray<FSailorRing> Hair;
	Hair.Add(MakeVerticalRing(FVector(0.2f, 0.0f, 126.4f), 12, 15.6f, 14.0f, 0.46f, 1.18f, 1.14f));
	Hair.Add(MakeVerticalRing(FVector(0.0f, 0.0f, 134.4f), 12, 16.2f, 14.4f, 0.54f, 1.18f, 1.14f));
	Hair.Add(MakeVerticalRing(FVector(-0.2f, 0.0f, 141.6f), 12, 14.2f, 13.0f, 0.72f, 1.10f));
	Hair.Add(MakeVerticalRing(FVector(-0.2f, 0.0f, 148.6f), 12, 7.0f, 6.6f));
	LoftRings(Mesh, Hair, SailorPalette::Hair, false, true);

	for (const float Side : {-1.0f, 1.0f})
	{
		TArray<FSailorRing> Lock;
		Lock.Add(MakeShapedRing(FVector(3.2f, Side * 15.2f, 135.6f), FVector::YAxisVector, FVector::XAxisVector, 6, 3.2f, 2.8f));
		Lock.Add(MakeShapedRing(FVector(2.0f, Side * 17.2f, 129.0f), FVector::YAxisVector, FVector::XAxisVector, 6, 3.4f, 2.9f));
		Lock.Add(MakeShapedRing(FVector(0.8f, Side * 16.4f, 122.6f), FVector::YAxisVector, FVector::XAxisVector, 6, 2.6f, 2.2f));
		LoftRings(Mesh, Lock, SailorPalette::Hair, true, true);
	}

	TArray<FSailorRing> Nape;
	Nape.Add(MakeHangingRing(FVector(-8.6f, 0.0f, 128.4f), 8, 8.4f, 2.4f));
	Nape.Add(MakeHangingRing(FVector(-10.4f, 0.0f, 122.6f), 8, 7.6f, 2.2f));
	Nape.Add(MakeHangingRing(FVector(-9.8f, 0.0f, 117.4f), 8, 5.8f, 1.8f));
	LoftRings(Mesh, Nape, SailorPalette::Hair, true, true);
}

static void BuildShirt(FSailorMeshData& Mesh)
{
	const int32 Sides = 14;
	TArray<FSailorRing> Shirt;
	struct FStation { float Z; float X; float U; float V; float Front; float Back; float Fold; float Phase; };
	const FStation Stations[] = {
		{71.5f, 0.8f, 20.2f, 16.0f, 1.12f, 1.14f, 0.15f, 0.2f},
		{77.0f, 1.0f, 17.6f, 14.6f, 1.14f, 1.06f, 0.14f, 0.9f},
		{84.0f, 2.0f, 20.4f, 16.8f, 1.26f, 1.02f, 0.16f, 1.5f},
		{91.0f, 2.8f, 23.0f, 18.0f, 1.30f, 0.98f, 0.13f, 0.3f},
		{98.0f, 2.2f, 24.8f, 17.2f, 1.18f, 1.02f, 0.09f, 1.0f},
		{104.0f, 1.2f, 21.4f, 14.2f, 1.08f, 1.04f, 0.04f, 0.6f},
		{108.2f, 1.2f, 12.4f, 10.4f, 1.08f, 0.98f, 0.012f, 0.0f}
	};
	for (const FStation& Station : Stations)
	{
		Shirt.Add(MakeFoldedVerticalRing(
			FVector(Station.X, 0.0f, Station.Z),
			Sides,
			Station.U,
			Station.V,
			Station.Front,
			Station.Back,
			1.04f,
			Station.Fold,
			3.0f,
			Station.Phase));
	}
	LoftRings(Mesh, Shirt, SailorPalette::Shirt, true, false);

	TArray<FSailorRing> Collar;
	Collar.Add(MakeVerticalRing(FVector(2.2f, 0.0f, 107.6f), 12, 12.0f, 10.8f, 1.18f, 1.12f));
	Collar.Add(MakeVerticalRing(FVector(2.6f, 0.0f, 113.8f), 12, 11.4f, 10.2f, 1.20f, 1.14f));
	LoftRings(Mesh, Collar, SailorPalette::Navy, false, false);

	TArray<FSailorRing> BackFlap;
	BackFlap.Add(MakeHangingRing(FVector(-8.8f, 0.0f, 110.6f), 12, 16.8f, 1.8f, 0.03f, 2.0f, 0.3f));
	BackFlap.Add(MakeHangingRing(FVector(-13.4f, 0.0f, 102.4f), 12, 18.6f, 1.6f, 0.04f, 2.0f, 0.8f));
	BackFlap.Add(MakeHangingRing(FVector(-15.2f, 0.0f, 94.6f), 12, 17.4f, 1.4f, 0.03f, 2.0f, 1.2f));
	BackFlap.Add(MakeHangingRing(FVector(-14.6f, 0.0f, 88.8f), 12, 14.8f, 1.2f, 0.02f, 2.0f, 1.5f));
	LoftRings(Mesh, BackFlap, SailorPalette::Navy, true, true);

	for (const float Side : {-1.0f, 1.0f})
	{
		TArray<FSailorRing> ShoulderFlap;
		ShoulderFlap.Add(MakeShapedRing(FVector(-2.0f, Side * 8.4f, 109.4f), FVector::XAxisVector, FVector::ZAxisVector, 6, 6.4f, 1.4f));
		ShoulderFlap.Add(MakeShapedRing(FVector(-4.6f, Side * 14.8f, 104.6f), FVector::XAxisVector, FVector::ZAxisVector, 6, 7.2f, 1.3f));
		ShoulderFlap.Add(MakeShapedRing(FVector(-6.2f, Side * 18.4f, 99.8f), FVector::XAxisVector, FVector::ZAxisVector, 6, 6.4f, 1.1f));
		LoftRings(Mesh, ShoulderFlap, SailorPalette::Navy, true, true);

		TArray<FSailorRing> FrontFlap;
		FrontFlap.Add(MakeShapedRing(FVector(11.2f, Side * 3.0f, 111.8f), FVector::YAxisVector, FVector::XAxisVector, 8, 6.2f, 1.7f));
		FrontFlap.Add(MakeShapedRing(FVector(13.4f, Side * 6.6f, 105.0f), FVector::YAxisVector, FVector::XAxisVector, 8, 7.0f, 1.6f));
		FrontFlap.Add(MakeShapedRing(FVector(13.8f, Side * 8.6f, 98.2f), FVector::YAxisVector, FVector::XAxisVector, 8, 6.6f, 1.4f));
		FrontFlap.Add(MakeShapedRing(FVector(12.4f, Side * 9.2f, 92.6f), FVector::YAxisVector, FVector::XAxisVector, 8, 5.2f, 1.2f));
		LoftRings(Mesh, FrontFlap, SailorPalette::Navy, true, true);

		const TArray<FVector> SleevePath = {
			FVector(1.2f, Side * 22.4f, 102.0f),
			FVector(2.4f, Side * 27.2f, 94.4f),
			FVector(3.4f, Side * 29.0f, 87.6f),
			FVector(4.0f, Side * 29.2f, 82.4f)
		};
		const TArray<float> SleeveU = {9.2f, 8.6f, 8.0f, 7.8f};
		const TArray<float> SleeveV = {8.4f, 7.9f, 7.4f, 7.2f};
		TArray<FSailorRing> Sleeve = LoftAlongPath(SleevePath, SleeveU, SleeveV, 8, 1.06f, 0.94f);
		for (int32 Index = 0; Index < Sleeve.Num(); ++Index)
		{
			ApplyFolds(Sleeve[Index], 0.055f, 3.0f, 0.5f * Index);
		}
		LoftRings(Mesh, Sleeve, SailorPalette::Shirt, true, false);

		TArray<FSailorRing> Roll;
		Roll.Add(MakeVerticalRing(FVector(4.0f, Side * 29.2f, 83.2f), 8, 8.8f, 8.2f));
		Roll.Add(MakeVerticalRing(FVector(4.2f, Side * 29.0f, 79.6f), 8, 9.0f, 8.4f));
		Roll.Add(MakeVerticalRing(FVector(4.2f, Side * 28.8f, 77.2f), 8, 8.0f, 7.4f));
		LoftRings(Mesh, Roll, SailorPalette::Shirt, false, false);
	}
}

static void BuildTrousers(FSailorMeshData& Mesh)
{
	TArray<FSailorRing> Seat;
	Seat.Add(MakeFoldedVerticalRing(FVector(0.2f, 0.0f, 44.5f), 12, 18.8f, 14.6f, 1.04f, 1.14f, 1.08f, 0.05f, 2.0f, 0.3f));
	Seat.Add(MakeFoldedVerticalRing(FVector(0.3f, 0.0f, 54.0f), 12, 20.2f, 15.4f, 1.04f, 1.12f, 1.06f, 0.055f, 2.0f, 0.8f));
	Seat.Add(MakeFoldedVerticalRing(FVector(0.4f, 0.0f, 68.0f), 12, 19.4f, 14.6f, 1.08f, 1.06f, 1.02f, 0.04f, 2.0f, 1.1f));
	Seat.Add(MakeFoldedVerticalRing(FVector(0.5f, 0.0f, 74.5f), 12, 18.2f, 13.8f, 1.08f, 1.04f, 1.02f, 0.03f, 2.0f, 1.3f));
	LoftRings(Mesh, Seat, SailorPalette::Trousers, true, false);

	for (const float Side : {-1.0f, 1.0f})
	{
		const TArray<FVector> Path = {
			FVector(0.5f, Side * 8.6f, 64.0f),
			FVector(0.9f, Side * 10.0f, 52.0f),
			FVector(1.2f, Side * 10.8f, 40.0f),
			FVector(1.3f, Side * 11.0f, 30.0f),
			FVector(1.1f, Side * 10.8f, 22.0f),
			FVector(0.9f, Side * 10.6f, 16.8f)
		};
		const TArray<float> RadiusU = {13.2f, 12.8f, 11.6f, 10.8f, 10.0f, 9.4f};
		const TArray<float> RadiusV = {13.6f, 13.2f, 11.8f, 11.0f, 10.2f, 9.6f};
		TArray<FSailorRing> Leg = LoftAlongPath(Path, RadiusU, RadiusV, 10, 1.06f, 1.00f);
		for (int32 Index = 0; Index < Leg.Num(); ++Index)
		{
			ApplyFolds(Leg[Index], 0.045f - 0.004f * Index, 3.0f, 0.4f * Index + Side);
		}
		LoftRings(Mesh, Leg, SailorPalette::Trousers, false, false);
	}
}

static void BuildBoots(FSailorMeshData& Mesh)
{
	for (const float Side : {-1.0f, 1.0f})
	{
		const float Y = Side * 11.0f;
		TArray<FSailorRing> Shaft;
		Shaft.Add(MakeVerticalRing(FVector(0.6f, Y, 26.4f), 10, 9.2f, 9.4f, 1.04f, 1.04f));
		Shaft.Add(MakeVerticalRing(FVector(0.8f, Y, 20.0f), 10, 8.8f, 9.2f, 1.06f, 1.06f));
		Shaft.Add(MakeVerticalRing(FVector(1.2f, Y, 13.4f), 10, 8.6f, 9.6f, 1.14f, 1.08f));
		Shaft.Add(MakeVerticalRing(FVector(1.8f, Y, 8.0f), 10, 8.8f, 10.2f, 1.18f, 1.10f));
		Shaft.Add(MakeVerticalRing(FVector(2.4f, Y, 5.6f), 10, 8.6f, 10.6f, 1.16f, 1.08f));
		LoftRings(Mesh, Shaft, SailorPalette::Boot, true, false);

		TArray<FSailorRing> Fold;
		Fold.Add(MakeVerticalRing(FVector(0.6f, Y, 29.2f), 10, 10.4f, 10.6f, 1.04f, 1.04f));
		Fold.Add(MakeVerticalRing(FVector(0.6f, Y, 25.6f), 10, 10.8f, 11.0f, 1.04f, 1.04f));
		Fold.Add(MakeVerticalRing(FVector(0.8f, Y, 22.8f), 10, 9.8f, 10.0f));
		LoftRings(Mesh, Fold, SailorPalette::Boot, false, false);

		TArray<FSailorRing> Foot;
		Foot.Add(MakeShapedRing(FVector(-5.2f, Y, 7.0f), FVector::YAxisVector, FVector::ZAxisVector, 10, 8.4f, 6.6f, 1.00f, 1.14f));
		Foot.Add(MakeShapedRing(FVector(2.2f, Y, 6.6f), FVector::YAxisVector, FVector::ZAxisVector, 10, 8.8f, 6.2f, 1.08f, 1.00f));
		Foot.Add(MakeShapedRing(FVector(10.0f, Y, 6.2f), FVector::YAxisVector, FVector::ZAxisVector, 10, 9.2f, 5.6f, 1.06f, 0.96f));
		Foot.Add(MakeShapedRing(FVector(17.2f, Y, 5.8f), FVector::YAxisVector, FVector::ZAxisVector, 10, 8.4f, 4.8f, 1.04f, 0.94f));
		Foot.Add(MakeShapedRing(FVector(22.4f, Y, 5.4f), FVector::YAxisVector, FVector::ZAxisVector, 10, 6.4f, 3.4f));
		LoftRings(Mesh, Foot, SailorPalette::Boot, true, true);

		TArray<FSailorRing> Heel;
		Heel.Add(MakeShapedRing(FVector(-6.2f, Y, 3.8f), FVector::YAxisVector, FVector::ZAxisVector, 8, 7.2f, 3.6f));
		Heel.Add(MakeShapedRing(FVector(-2.4f, Y, 3.6f), FVector::YAxisVector, FVector::ZAxisVector, 8, 7.4f, 3.4f));
		LoftRings(Mesh, Heel, SailorPalette::Boot, true, true);

		TArray<FSailorRing> Sole;
		Sole.Add(MakeShapedRing(FVector(-6.8f, Y, 1.8f), FVector::YAxisVector, FVector::ZAxisVector, 10, 8.4f, 2.4f));
		Sole.Add(MakeShapedRing(FVector(6.4f, Y, 1.7f), FVector::YAxisVector, FVector::ZAxisVector, 10, 8.8f, 2.3f));
		Sole.Add(MakeShapedRing(FVector(21.6f, Y, 1.6f), FVector::YAxisVector, FVector::ZAxisVector, 10, 5.6f, 2.0f));
		LoftRings(Mesh, Sole, SailorPalette::BootSole, true, true);
	}
}

static void BuildBelt(FSailorMeshData& Mesh)
{
	TArray<FSailorRing> Belt;
	Belt.Add(MakeVerticalRing(FVector(0.8f, 0.0f, 73.8f), 12, 20.6f, 16.0f, 1.08f, 1.06f));
	Belt.Add(MakeVerticalRing(FVector(0.8f, 0.0f, 80.2f), 12, 20.8f, 16.2f, 1.08f, 1.06f));
	LoftRings(Mesh, Belt, SailorPalette::Belt, false, false);
	AddOrientedBox(Mesh, FVector(17.4f, 0.0f, 77.0f), FVector(1.7f, 3.8f, 2.8f), SailorPalette::Buckle);

	TArray<FSailorRing> Pouch;
	Pouch.Add(MakeShapedRing(FVector(2.6f, 17.8f, 73.6f), FVector::XAxisVector, FVector::YAxisVector, 8, 3.8f, 2.4f));
	Pouch.Add(MakeShapedRing(FVector(2.8f, 19.8f, 69.0f), FVector::XAxisVector, FVector::YAxisVector, 8, 4.2f, 2.6f));
	Pouch.Add(MakeShapedRing(FVector(2.6f, 19.4f, 64.8f), FVector::XAxisVector, FVector::YAxisVector, 8, 3.6f, 2.2f));
	LoftRings(Mesh, Pouch, SailorPalette::Belt, true, true);
}

static void BuildAccessories(FSailorMeshData& Mesh)
{
	TArray<FSailorRing> Cap;
	Cap.Add(MakeVerticalRing(FVector(0.8f, 0.0f, 142.8f), 12, 16.2f, 15.0f, 0.94f, 1.08f));
	Cap.Add(MakeVerticalRing(FVector(0.2f, 0.0f, 148.4f), 12, 15.8f, 14.6f, 0.96f, 1.08f));
	Cap.Add(MakeVerticalRing(FVector(-0.2f, 0.0f, 153.4f), 12, 12.0f, 11.2f, 0.98f, 1.04f));
	Cap.Add(MakeVerticalRing(FVector(-0.2f, 0.0f, 156.4f), 12, 4.6f, 4.2f));
	LoftRings(Mesh, Cap, SailorPalette::Navy, false, true);

	TArray<FSailorRing> Band;
	Band.Add(MakeVerticalRing(FVector(0.9f, 0.0f, 143.2f), 12, 16.6f, 15.4f, 0.96f, 1.06f));
	Band.Add(MakeVerticalRing(FVector(0.8f, 0.0f, 146.2f), 12, 16.5f, 15.3f, 0.96f, 1.06f));
	LoftRings(Mesh, Band, SailorPalette::CapBand, false, false);
	AddEllipsoid(Mesh, FVector(8.4f, 14.6f, 144.6f), FVector(1.2f, 1.2f, 1.2f), 8, 5, SailorPalette::Buckle);

	TArray<FSailorRing> Brim;
	Brim.Add(MakeShapedRing(FVector(11.0f, 0.0f, 142.0f), FVector::YAxisVector, FVector::ZAxisVector, 12, 13.6f, 2.6f));
	Brim.Add(MakeShapedRing(FVector(17.6f, 0.0f, 140.6f), FVector::YAxisVector, FVector::ZAxisVector, 12, 12.2f, 2.0f));
	Brim.Add(MakeShapedRing(FVector(22.0f, 0.0f, 139.6f), FVector::YAxisVector, FVector::ZAxisVector, 12, 8.8f, 1.6f));
	LoftRings(Mesh, Brim, SailorPalette::Navy, true, true);

	TArray<FSailorRing> Cloth;
	Cloth.Add(MakeVerticalRing(FVector(3.4f, 0.0f, 111.2f), 10, 11.8f, 10.6f, 1.22f, 0.90f));
	Cloth.Add(MakeVerticalRing(FVector(5.2f, 0.0f, 105.8f), 10, 10.2f, 9.2f, 1.28f, 0.86f));
	LoftRings(Mesh, Cloth, SailorPalette::Kerchief, false, false);
	AddEllipsoid(Mesh, FVector(13.6f, 0.0f, 104.2f), FVector(3.6f, 3.8f, 3.0f), 8, 5, SailorPalette::Kerchief);

	TArray<FSailorRing> LeftTail;
	LeftTail.Add(MakeShapedRing(FVector(15.2f, -2.4f, 101.6f), FVector::YAxisVector, FVector::XAxisVector, 6, 3.2f, 1.3f));
	LeftTail.Add(MakeShapedRing(FVector(16.4f, -3.6f, 94.0f), FVector::YAxisVector, FVector::XAxisVector, 6, 3.5f, 1.1f));
	LeftTail.Add(MakeShapedRing(FVector(15.6f, -3.2f, 86.0f), FVector::YAxisVector, FVector::XAxisVector, 6, 2.6f, 0.85f));
	LoftRings(Mesh, LeftTail, SailorPalette::Kerchief, true, true);

	TArray<FSailorRing> RightTail;
	RightTail.Add(MakeShapedRing(FVector(15.2f, 2.4f, 101.4f), FVector::YAxisVector, FVector::XAxisVector, 6, 3.1f, 1.25f));
	RightTail.Add(MakeShapedRing(FVector(16.2f, 3.8f, 93.4f), FVector::YAxisVector, FVector::XAxisVector, 6, 3.3f, 1.05f));
	RightTail.Add(MakeShapedRing(FVector(15.4f, 3.4f, 85.4f), FVector::YAxisVector, FVector::XAxisVector, 6, 2.4f, 0.8f));
	LoftRings(Mesh, RightTail, SailorPalette::Kerchief, true, true);
}

FSailorBuildResult FSailorMeshBuilder::BuildSailor()
{
	FSailorBuildResult Result;
	BuildBody(Result.Body);
	BuildHead(Result.Head);
	BuildShirt(Result.Shirt);
	BuildTrousers(Result.Trousers);
	BuildBoots(Result.Boots);
	BuildBelt(Result.Belt);
	BuildAccessories(Result.Accessories);

	Result.Body.RecalculateSmoothNormals();
	Result.Head.RecalculateSmoothNormals();
	Result.Shirt.RecalculateSmoothNormals();
	Result.Trousers.RecalculateSmoothNormals();
	Result.Boots.RecalculateSmoothNormals();
	Result.Belt.RecalculateSmoothNormals();
	Result.Accessories.RecalculateSmoothNormals();
	return Result;
}

void FSailorMeshBuilder::ApplyMesh(UProceduralMeshComponent* Component, const FSailorMeshData& Mesh)
{
	if (!Component)
	{
		return;
	}

	TArray<FProcMeshTangent> Tangents;
	Component->CreateMeshSection_LinearColor(
		0,
		Mesh.Positions,
		Mesh.Indices,
		Mesh.Normals,
		Mesh.UVs,
		Mesh.Colors,
		Tangents,
		false,
		false);
}
