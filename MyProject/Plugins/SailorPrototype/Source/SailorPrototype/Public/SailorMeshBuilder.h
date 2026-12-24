#pragma once

#include "CoreMinimal.h"

class UProceduralMeshComponent;

/** Named mesh buffers for one logical sailor part. Units are centimetres. */
struct FSailorMeshData
{
	TArray<FVector> Positions;
	TArray<FVector> Normals;
	TArray<FVector2D> UVs;
	TArray<FLinearColor> Colors;
	TArray<int32> Indices;

	int32 TriangleCount() const { return Indices.Num() / 3; }
	void Append(const FSailorMeshData& Other);
	void RecalculateSmoothNormals();
};

struct FSailorBuildResult
{
	FSailorMeshData Body;
	FSailorMeshData Head;
	FSailorMeshData Shirt;
	FSailorMeshData Trousers;
	FSailorMeshData Boots;
	FSailorMeshData Belt;
	FSailorMeshData Accessories;

	int32 TriangleCount() const;
};

/** Builds a stylised low-poly sailor from shaped cross-sections and reusable lofts. */
class FSailorMeshBuilder
{
public:
	static FSailorBuildResult BuildSailor();
	static void ApplyMesh(UProceduralMeshComponent* Component, const FSailorMeshData& Mesh);
};
