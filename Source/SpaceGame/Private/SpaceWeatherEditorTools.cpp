#include "SpaceWeatherEditorTools.h"

#include "Engine/VolumeTexture.h"
#include "PlanetWeather.h"

#if WITH_EDITOR
#include "AssetRegistry/AssetRegistryModule.h"
#include "Misc/PackageName.h"
#include "UObject/Package.h"
#endif

UVolumeTexture* USpaceWeatherEditorTools::BuildCloudVolume(const FString& Layer)
{
#if WITH_EDITOR
	planet::WeatherVolume Field;
	if (Layer == TEXT("Pressure")) { Field = planet::WeatherVolume::Pressure; }
	else if (Layer == TEXT("Billow")) { Field = planet::WeatherVolume::Billow; }
	else if (Layer == TEXT("Erosion")) { Field = planet::WeatherVolume::Erosion; }
	else { return nullptr; }

	const FString Name = TEXT("T_Cloud_") + Layer;
	const FString LongName = TEXT("/Game/Planet/Weather/") + Name;
	const bool bNew = !FPackageName::DoesPackageExist(LongName);
	UVolumeTexture* Volume = bNew
		? NewObject<UVolumeTexture>(CreatePackage(*LongName), FName(*Name), RF_Public | RF_Standalone)
		: LoadObject<UVolumeTexture>(nullptr, *(LongName + TEXT(".") + Name));
	if (!Volume) { return nullptr; }

	const int32 Size = Field == planet::WeatherVolume::Erosion ? 32 : 128;
	const double Step = 1. / static_cast<double>(Size);
	auto Sample = [Field, Step](int32 I, int32 J, int32 K, void* Value)
	{
		const planet::Vec3d UV((I + .5) * Step, (J + .5) * Step, (K + .5) * Step);
		const auto Sampled = planet::weatherVoxel(Field, UV);
		auto Byte = [](double Channel) { return static_cast<uint8>(planet::saturate(Channel) * 255. + .5); };
		*static_cast<FColor*>(Value) = FColor(Byte(Sampled.r), Byte(Sampled.g), Byte(Sampled.b), Byte(Sampled.a));
	};

	Volume->Modify();
	Volume->PreEditChange(nullptr);
	Volume->SRGB = false;
	// Each channel drives a different scale or deformation. BC colour
	// endpoints link unrelated channels and leave flat 4x4 cells visible
	// across kilometres of empty sky. Keep all four scalar fields intact.
	Volume->CompressionSettings = TC_Masks;
	Volume->CompressionNone = true;
	Volume->Filter = TF_Trilinear;
	Volume->NeverStream = true;
	Volume->MipGenSettings = TMGS_SimpleAverage;
	Volume->AddressMode = TA_Wrap;
	const bool bReady = Volume->UpdateSourceFromFunction(Sample, Size, Size, Size, TSF_BGRA8);
	Volume->PostEditChange();
	if (!bReady) { return nullptr; }
	if (bNew) { FAssetRegistryModule::AssetCreated(Volume); }
	Volume->MarkPackageDirty();
	return Volume;
#else
	return nullptr;
#endif
}
