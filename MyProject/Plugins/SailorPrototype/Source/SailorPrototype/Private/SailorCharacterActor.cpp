#include "SailorCharacterActor.h"

#include "SailorMeshBuilder.h"
#include "ProceduralMeshComponent.h"
#include "Materials/MaterialInterface.h"

ASailorCharacterActor::ASailorCharacterActor()
{
	PrimaryActorTick.bCanEverTick = false;

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);

	auto MakePart = [this](const TCHAR* Name) -> UProceduralMeshComponent*
	{
		UProceduralMeshComponent* Component = CreateDefaultSubobject<UProceduralMeshComponent>(Name);
		Component->SetupAttachment(Root);
		Component->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Component->bUseAsyncCooking = false;
		return Component;
	};

	BodyMesh = MakePart(TEXT("Body"));
	HeadMesh = MakePart(TEXT("Head"));
	ShirtMesh = MakePart(TEXT("Shirt"));
	TrouserMesh = MakePart(TEXT("Trousers"));
	BootMesh = MakePart(TEXT("Boots"));
	BeltMesh = MakePart(TEXT("Belt"));
	AccessoryMesh = MakePart(TEXT("Accessories"));
}

void ASailorCharacterActor::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	RebuildCharacter();
}

void ASailorCharacterActor::BeginPlay()
{
	Super::BeginPlay();
	RebuildCharacter();
}

void ASailorCharacterActor::ApplyPartMaterial(UProceduralMeshComponent* Component)
{
	if (!Component)
	{
		return;
	}

	if (UMaterialInterface* Material = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/SailorPrototype/M_Sailor.M_Sailor")))
	{
		Component->SetMaterial(0, Material);
	}
}

void ASailorCharacterActor::RebuildCharacter()
{
	const FSailorBuildResult Built = FSailorMeshBuilder::BuildSailor();
	FSailorMeshBuilder::ApplyMesh(BodyMesh, Built.Body);
	FSailorMeshBuilder::ApplyMesh(HeadMesh, Built.Head);
	FSailorMeshBuilder::ApplyMesh(ShirtMesh, Built.Shirt);
	FSailorMeshBuilder::ApplyMesh(TrouserMesh, Built.Trousers);
	FSailorMeshBuilder::ApplyMesh(BootMesh, Built.Boots);
	FSailorMeshBuilder::ApplyMesh(BeltMesh, Built.Belt);
	FSailorMeshBuilder::ApplyMesh(AccessoryMesh, Built.Accessories);

	ApplyPartMaterial(BodyMesh);
	ApplyPartMaterial(HeadMesh);
	ApplyPartMaterial(ShirtMesh);
	ApplyPartMaterial(TrouserMesh);
	ApplyPartMaterial(BootMesh);
	ApplyPartMaterial(BeltMesh);
	ApplyPartMaterial(AccessoryMesh);

	TriangleCount = Built.TriangleCount();
	UE_LOG(LogTemp, Display, TEXT("Sailor prototype rebuilt: %d triangles"), TriangleCount);
}
