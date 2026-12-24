#include "SailorStudioActor.h"

#include "SailorMeshBuilder.h"
#include "ProceduralMeshComponent.h"

namespace
{
	void AddQuad(FSailorMeshData& Mesh, const FVector& A, const FVector& B, const FVector& C, const FVector& D, const FLinearColor& Color)
	{
		const int32 Base = Mesh.Positions.Num();
		const FVector Normal = FVector::CrossProduct(C - A, B - A).GetSafeNormal();
		Mesh.Positions.Append({A, B, C, D});
		Mesh.Normals.Append({Normal, Normal, Normal, Normal});
		Mesh.UVs.Append({FVector2D(0, 0), FVector2D(1, 0), FVector2D(1, 1), FVector2D(0, 1)});
		Mesh.Colors.Append({Color, Color, Color, Color});
		Mesh.Indices.Append({Base, Base + 2, Base + 1, Base, Base + 3, Base + 2});
	}
}

ASailorStudioActor::ASailorStudioActor()
{
	PrimaryActorTick.bCanEverTick = false;

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);

	FloorMesh = CreateDefaultSubobject<UProceduralMeshComponent>(TEXT("Floor"));
	FloorMesh->SetupAttachment(Root);
	FloorMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);

	BackdropMesh = CreateDefaultSubobject<UProceduralMeshComponent>(TEXT("Backdrop"));
	BackdropMesh->SetupAttachment(Root);
	BackdropMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
}

void ASailorStudioActor::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	RebuildStudio();
}

void ASailorStudioActor::BeginPlay()
{
	Super::BeginPlay();
	RebuildStudio();
}

void ASailorStudioActor::RebuildStudio()
{
	FSailorMeshData Floor;
	FSailorMeshData Backdrop;
	const FLinearColor FloorColor(0.52f, 0.53f, 0.55f);
	const FLinearColor WallColor(0.70f, 0.71f, 0.73f);

	const float FloorZ = 0.0f;
	const float FloorBottom = -8.0f;
	AddQuad(Floor,
		FVector(-1800.0f, -1800.0f, FloorZ),
		FVector(-1800.0f, 1800.0f, FloorZ),
		FVector(1800.0f, 1800.0f, FloorZ),
		FVector(1800.0f, -1800.0f, FloorZ),
		FloorColor);
	AddQuad(Floor,
		FVector(-1800.0f, -1800.0f, FloorBottom),
		FVector(1800.0f, -1800.0f, FloorBottom),
		FVector(1800.0f, 1800.0f, FloorBottom),
		FVector(-1800.0f, 1800.0f, FloorBottom),
		FloorColor);
	AddQuad(Floor,
		FVector(-1800.0f, -1800.0f, FloorBottom),
		FVector(-1800.0f, -1800.0f, FloorZ),
		FVector(1800.0f, -1800.0f, FloorZ),
		FVector(1800.0f, -1800.0f, FloorBottom),
		FloorColor);
	AddQuad(Floor,
		FVector(1800.0f, -1800.0f, FloorBottom),
		FVector(1800.0f, -1800.0f, FloorZ),
		FVector(1800.0f, 1800.0f, FloorZ),
		FVector(1800.0f, 1800.0f, FloorBottom),
		FloorColor);
	AddQuad(Floor,
		FVector(1800.0f, 1800.0f, FloorBottom),
		FVector(1800.0f, 1800.0f, FloorZ),
		FVector(-1800.0f, 1800.0f, FloorZ),
		FVector(-1800.0f, 1800.0f, FloorBottom),
		FloorColor);
	AddQuad(Floor,
		FVector(-1800.0f, 1800.0f, FloorBottom),
		FVector(-1800.0f, 1800.0f, FloorZ),
		FVector(-1800.0f, -1800.0f, FloorZ),
		FVector(-1800.0f, -1800.0f, FloorBottom),
		FloorColor);

	auto AddWall = [&](const FVector& A, const FVector& B, const FVector& C, const FVector& D)
	{
		AddQuad(Backdrop, A, B, C, D, WallColor);
		AddQuad(Backdrop, D, C, B, A, WallColor);
	};

	AddWall(
		FVector(-560.0f, -1800.0f, -200.0f),
		FVector(-560.0f, 1800.0f, -200.0f),
		FVector(-560.0f, 1800.0f, 1400.0f),
		FVector(-560.0f, -1800.0f, 1400.0f));
	AddWall(
		FVector(560.0f, 1800.0f, -200.0f),
		FVector(560.0f, -1800.0f, -200.0f),
		FVector(560.0f, -1800.0f, 1400.0f),
		FVector(560.0f, 1800.0f, 1400.0f));
	AddWall(
		FVector(-1800.0f, 560.0f, -200.0f),
		FVector(1800.0f, 560.0f, -200.0f),
		FVector(1800.0f, 560.0f, 1400.0f),
		FVector(-1800.0f, 560.0f, 1400.0f));
	AddWall(
		FVector(1800.0f, -560.0f, -200.0f),
		FVector(-1800.0f, -560.0f, -200.0f),
		FVector(-1800.0f, -560.0f, 1400.0f),
		FVector(1800.0f, -560.0f, 1400.0f));

	Floor.RecalculateSmoothNormals();
	Backdrop.RecalculateSmoothNormals();
	for (int32 Index = 0; Index < Floor.Positions.Num(); ++Index)
	{
		if (FMath::IsNearlyEqual(Floor.Positions[Index].Z, 0.0f))
		{
			Floor.Normals[Index] = FVector::UpVector;
		}
	}
	FSailorMeshBuilder::ApplyMesh(FloorMesh, Floor);
	FSailorMeshBuilder::ApplyMesh(BackdropMesh, Backdrop);

	UMaterialInterface* Material = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/SailorPrototype/M_SailorStudio.M_SailorStudio"));
	if (!Material)
	{
		Material = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/SailorPrototype/M_Sailor.M_Sailor"));
	}
	if (Material)
	{
		FloorMesh->SetMaterial(0, Material);
		BackdropMesh->SetMaterial(0, Material);
	}
}
