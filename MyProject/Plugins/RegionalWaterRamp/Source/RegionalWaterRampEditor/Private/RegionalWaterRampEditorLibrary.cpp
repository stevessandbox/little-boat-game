#include "RegionalWaterRampEditorLibrary.h"

#include "ActorFactories/ActorFactory.h"
#include "Editor.h"
#include "Engine/World.h"
#include "MaterialEditingLibrary.h"
#include "Materials/Material.h"
#include "Materials/MaterialExpressionAdd.h"
#include "Materials/MaterialExpressionComponentMask.h"
#include "Materials/MaterialExpressionConstant3Vector.h"
#include "Materials/MaterialExpressionFunctionInput.h"
#include "Materials/MaterialExpressionFunctionOutput.h"
#include "Materials/MaterialExpressionLinearInterpolate.h"
#include "Materials/MaterialExpressionMaterialFunctionCall.h"
#include "Materials/MaterialExpressionMultiply.h"
#include "Materials/MaterialExpressionScalarParameter.h"
#include "Materials/MaterialExpressionSetMaterialAttributes.h"
#include "Materials/MaterialExpressionSmoothStep.h"
#include "Materials/MaterialExpressionWorldPosition.h"
#include "Materials/MaterialFunction.h"
#include "Modules/ModuleManager.h"
#include "RegionalWaterRampLake.h"
#include "WaterWaves.h"

IMPLEMENT_MODULE(FDefaultModuleImpl, RegionalWaterRampEditor)

namespace
{
	bool IsOwned(const UObject* Asset)
	{
		return Asset && Asset->GetPathName().StartsWith(TEXT("/Game/RegionalWaterRamp/"));
	}

	template <typename T>
	T* Add(UMaterial* Material, UMaterialFunction* Function, int32 X, int32 Y, const TCHAR* Comment = nullptr)
	{
		T* Node = CastChecked<T>(UMaterialEditingLibrary::CreateMaterialExpressionEx(Material, Function, T::StaticClass(), nullptr, X, Y));
		if (Comment)
		{
			Node->Desc = Comment;
			Node->bCommentBubbleVisible = true;
		}
		return Node;
	}

	UMaterialExpressionScalarParameter* Param(UMaterialFunction* Function, FName Name, float Default, int32 Y)
	{
		auto* Node = Add<UMaterialExpressionScalarParameter>(nullptr, Function, -900, Y);
		Node->ParameterName = Name;
		Node->DefaultValue = Default;
		Node->Group = TEXT("Regional Water Ramp");
		return Node;
	}

	int32 FindOutput(const UMaterialExpressionMaterialFunctionCall* Call, const TCHAR* Name)
	{
		for (int32 Index = 0; Index < Call->FunctionOutputs.Num(); ++Index)
		{
			if (Call->FunctionOutputs[Index].Output.OutputName == FName(Name))
			{
				return Index;
			}
		}
		return INDEX_NONE;
	}
}

FString URegionalWaterRampEditorLibrary::BuildRampFunction(UMaterialFunction* Function)
{
	if (!IsOwned(Function))
	{
		return TEXT("ERROR: function is not under /Game/RegionalWaterRamp/");
	}
	UMaterialEditingLibrary::DeleteAllMaterialExpressionsInFunction(Function);

	const URegionalWaterRampLakeComponent* Defaults = GetDefault<URegionalWaterRampLakeComponent>();
	using C = URegionalWaterRampLakeComponent;

	auto* World = Add<UMaterialExpressionWorldPosition>(nullptr, Function, -1500, -200, TEXT("Undisplaced absolute world position"));
	World->WorldPositionShaderOffset = WPT_ExcludeAllShaderOffsets;

	auto* Input = Add<UMaterialExpressionFunctionInput>(nullptr, Function, -1200, -200);
	Input->InputName = TEXT("Position");
	Input->InputType = FunctionInput_Vector3;
	Input->bUsePreviewValueAsDefault = true;
	Input->Preview.Connect(0, World);

	auto* MaskX = Add<UMaterialExpressionComponentMask>(nullptr, Function, -900, -200, TEXT("World X"));
	MaskX->R = true;
	MaskX->G = false;
	MaskX->B = false;
	MaskX->A = false;
	MaskX->Input.Connect(0, Input);

	auto* Start = Param(Function, C::StartParam, Defaults->RampStartX, 0);
	auto* Width = Param(Function, C::WidthParam, Defaults->RampWidth, 120);
	auto* Low = Param(Function, C::LowParam, Defaults->LowMultiplier, 300);
	auto* High = Param(Function, C::HighParam, Defaults->HighMultiplier, 420);

	auto* End = Add<UMaterialExpressionAdd>(nullptr, Function, -600, 60, TEXT("Ramp end"));
	End->A.Connect(0, Start);
	End->B.Connect(0, Width);

	auto* Step = Add<UMaterialExpressionSmoothStep>(nullptr, Function, -400, -60);
	Step->Min.Connect(0, Start);
	Step->Max.Connect(0, End);
	Step->Value.Connect(0, MaskX);

	auto* Blend = Add<UMaterialExpressionLinearInterpolate>(nullptr, Function, -150, 100);
	Blend->A.Connect(0, Low);
	Blend->B.Connect(0, High);
	Blend->Alpha.Connect(0, Step);

	auto* Output = Add<UMaterialExpressionFunctionOutput>(nullptr, Function, 150, 100);
	Output->OutputName = TEXT("Multiplier");
	Output->A.Connect(0, Blend);

	Function->Description = TEXT("Static smoothstep Gerstner amplitude multiplier along absolute world X.");
	UMaterialEditingLibrary::UpdateMaterialFunction(Function);
	Function->MarkPackageDirty();
	return TEXT("OK");
}

FString URegionalWaterRampEditorLibrary::InsertRamp(UMaterial* Material, UMaterialFunction* RampFunction)
{
	if (!IsOwned(Material) || !IsOwned(RampFunction))
	{
		return TEXT("ERROR: assets must be under /Game/RegionalWaterRamp/");
	}

	const TArray<UMaterialExpression*> Existing = UMaterialEditingLibrary::GetMaterialExpressions(Material);
	UMaterialExpressionMaterialFunctionCall* Waves = nullptr;
	for (UMaterialExpression* Expression : Existing)
	{
		auto* Call = Cast<UMaterialExpressionMaterialFunctionCall>(Expression);
		if (!Call || !Call->MaterialFunction)
		{
			continue;
		}
		if (Call->MaterialFunction == RampFunction)
		{
			return TEXT("ERROR: ramp already inserted");
		}
		if (Call->MaterialFunction->GetName() == TEXT("ComputeGerstnerWaves"))
		{
			if (Waves)
			{
				return TEXT("ERROR: more than one ComputeGerstnerWaves call");
			}
			Waves = Call;
		}
	}
	if (!Waves)
	{
		return TEXT("ERROR: ComputeGerstnerWaves not found");
	}

	const int32 AttrIndex = FindOutput(Waves, TEXT("Wave Attributes"));
	const int32 NormalIndex = FindOutput(Waves, TEXT("Normal"));
	const int32 WpoIndex = FindOutput(Waves, TEXT("WPO"));
	if (AttrIndex == INDEX_NONE || NormalIndex == INDEX_NONE || WpoIndex == INDEX_NONE)
	{
		return TEXT("ERROR: unexpected ComputeGerstnerWaves outputs");
	}

	const int32 X = Waves->MaterialExpressionEditorX;
	const int32 Y = Waves->MaterialExpressionEditorY + 450;

	auto* Ramp = Add<UMaterialExpressionMaterialFunctionCall>(Material, nullptr, X - 300, Y, TEXT("Regional amplitude multiplier"));
	Ramp->SetMaterialFunction(RampFunction);
	if (Ramp->FunctionInputs.Num() != 1)
	{
		return TEXT("ERROR: ramp function input missing");
	}

	FString Report = FString::Printf(TEXT("waves=%s ramp=%s"), *Waves->GetName(), *Ramp->GetName());
	for (const FFunctionExpressionInput& In : Waves->FunctionInputs)
	{
		if (In.ExpressionInput && In.ExpressionInput->InputName == FName(TEXT("Override Position")) && In.Input.Expression)
		{
			Ramp->FunctionInputs[0].Input.Connect(In.Input.OutputIndex, In.Input.Expression);
			Report += FString::Printf(TEXT(" position=%s"), *In.Input.Expression->GetName());
		}
	}

	auto* Wpo = Add<UMaterialExpressionMultiply>(Material, nullptr, X, Y, TEXT("Scaled wave displacement"));
	Wpo->A.Connect(WpoIndex, Waves);
	Wpo->B.Connect(0, Ramp);

	auto* Up = Add<UMaterialExpressionConstant3Vector>(Material, nullptr, X - 300, Y + 250);
	Up->Constant = FLinearColor(0.0f, 0.0f, 1.0f, 0.0f);
	auto* Normal = Add<UMaterialExpressionLinearInterpolate>(Material, nullptr, X, Y + 200, TEXT("Scaled wave normal"));
	Normal->A.Connect(0, Up);
	Normal->B.Connect(NormalIndex, Waves);
	Normal->Alpha.Connect(0, Ramp);

	UMaterialExpressionSetMaterialAttributes* Attributes = nullptr;
	int32 Rewired = 0;
	for (UMaterialExpression* Expression : Existing)
	{
		for (FExpressionInputIterator It{ Expression }; It; ++It)
		{
			if (It->Expression != Waves)
			{
				continue;
			}
			const int32 Out = It->OutputIndex;
			if (Out == AttrIndex)
			{
				if (!Attributes)
				{
					Attributes = Add<UMaterialExpressionSetMaterialAttributes>(Material, nullptr, X + 300, Y, TEXT("Regional wave attributes"));
					Attributes->ConnectInputAttribute(MP_MaterialAttributes, Waves, AttrIndex);
					Attributes->ConnectInputAttribute(MP_Normal, Normal);
					Attributes->ConnectInputAttribute(MP_WorldPositionOffset, Wpo);
				}
				It->Connect(0, Attributes);
			}
			else if (Out == NormalIndex)
			{
				It->Connect(0, Normal);
			}
			else if (Out == WpoIndex)
			{
				It->Connect(0, Wpo);
			}
			else
			{
				return TEXT("ERROR: unexpected ComputeGerstnerWaves consumer");
			}
			Report += FString::Printf(TEXT(" rewired=%s[%d]"), *Expression->GetName(), Out);
			++Rewired;
		}
	}
	if (Rewired == 0)
	{
		return TEXT("ERROR: no ComputeGerstnerWaves consumers");
	}

	const TArray<FString> Errors = UMaterialEditingLibrary::RecompileMaterial(Material);
	Material->MarkPackageDirty();
	if (Errors.Num() > 0)
	{
		return TEXT("ERROR: ") + FString::Join(Errors, TEXT(" | "));
	}
	return TEXT("OK ") + Report;
}

ARegionalWaterRampLake* URegionalWaterRampEditorLibrary::SpawnRampLake(UWaterWavesAsset* Waves)
{
	UClass* FactoryClass = FindObject<UClass>(nullptr, TEXT("/Script/WaterEditor.WaterBodyLakeActorFactory"));
	UWorld* World = GEditor ? GEditor->GetEditorWorldContext().World() : nullptr;
	if (!FactoryClass || !World || !Waves)
	{
		return nullptr;
	}
	UActorFactory* Factory = NewObject<UActorFactory>(GetTransientPackage(), FactoryClass);
	Factory->NewActorClass = ARegionalWaterRampLake::StaticClass();
	auto* Lake = Cast<ARegionalWaterRampLake>(Factory->CreateActor(nullptr, World->GetCurrentLevel(), FTransform::Identity));
	if (!Lake)
	{
		return nullptr;
	}
	auto* Reference = Cast<UWaterWavesAssetReference>(Lake->GetWaterBodyComponent()->GetWaterWaves());
	if (!Reference)
	{
		Reference = NewObject<UWaterWavesAssetReference>(Lake, TEXT("LakeWaterWaves"), RF_Transactional);
		Lake->SetWaterWaves(Reference);
	}
	Reference->SetWaterWavesAsset(Waves);
	Lake->SetWaterWaves(Reference);
	return Lake;
}
