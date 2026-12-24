#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SailorCharacterActor.generated.h"

class UProceduralMeshComponent;

/**
 * Inspection actor for the procedural sailor.
 * Parts stay separate so later clothing, hair and equipment can replace one slot.
 */
UCLASS()
class SAILORPROTOTYPE_API ASailorCharacterActor : public AActor
{
	GENERATED_BODY()

public:
	ASailorCharacterActor();

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void BeginPlay() override;

	UFUNCTION(BlueprintCallable, Category = "Sailor")
	void RebuildCharacter();

	UFUNCTION(BlueprintCallable, Category = "Sailor")
	int32 GetTriangleCount() const { return TriangleCount; }

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Sailor")
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Sailor")
	TObjectPtr<UProceduralMeshComponent> BodyMesh;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Sailor")
	TObjectPtr<UProceduralMeshComponent> HeadMesh;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Sailor")
	TObjectPtr<UProceduralMeshComponent> ShirtMesh;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Sailor")
	TObjectPtr<UProceduralMeshComponent> TrouserMesh;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Sailor")
	TObjectPtr<UProceduralMeshComponent> BootMesh;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Sailor")
	TObjectPtr<UProceduralMeshComponent> BeltMesh;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Sailor")
	TObjectPtr<UProceduralMeshComponent> AccessoryMesh;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Sailor")
	int32 TriangleCount = 0;

private:
	void ApplyPartMaterial(UProceduralMeshComponent* Component);
};
