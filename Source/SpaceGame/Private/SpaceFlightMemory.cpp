#include "SpaceFlightMemory.h"

#include "Dom/JsonObject.h"
#include "Engine/Texture2D.h"
#include "ImageUtils.h"
#include "IImageWrapper.h"
#include "IImageWrapperModule.h"
#include "Misc/Base64.h"
#include "Misc/Crc.h"
#include "Modules/ModuleManager.h"
#include "SpaceDayTripLines.h"

namespace
{
	bool IsFlightPrint(const TArray<uint8>& Data)
	{
		if (Data.Num()<64 || Data.Num()>512*1024) { return false; }
		auto& Images = FModuleManager::LoadModuleChecked<IImageWrapperModule>(TEXT("ImageWrapper"));
		auto Header = Images.CreateImageWrapper(EImageFormat::JPEG);
		if (!Header || !Header->SetCompressed(Data.GetData(),Data.Num())) { return false; }
		return Header->GetWidth()>0 && Header->GetHeight()>0 &&
			Header->GetWidth()<=1024 && Header->GetHeight()<=640;
	}
}

TSharedRef<FJsonObject> FSpaceFlightMemory::Save() const
{
	auto Entry = MakeShared<FJsonObject>();
	Entry->SetNumberField(TEXT("day"),Day);
	Entry->SetNumberField(TEXT("height_m"),HeightM);
	Entry->SetNumberField(TEXT("view"),int32(View));
	Entry->SetNumberField(TEXT("crc"),FCrc::MemCrc32(Jpeg.GetData(),Jpeg.Num()));
	Entry->SetStringField(TEXT("jpg"),FBase64::Encode(Jpeg));
	return Entry;
}

TSharedPtr<FSpaceFlightMemory> FSpaceFlightMemory::Load(const TSharedPtr<FJsonObject>& Entry)
{
	using namespace SpaceTripCamera;
	int32 Kind = -1;
	uint32 Crc = 0;
	FString Compressed;
	auto Image = MakeShared<FSpaceFlightMemory>();
	if (!Entry || !Entry->TryGetNumberField(TEXT("day"),Image->Day) || Image->Day<0 ||
		!Entry->TryGetNumberField(TEXT("height_m"),Image->HeightM) || Image->HeightM<30 ||
		!Entry->TryGetNumberField(TEXT("view"),Kind) || Kind<0 || Kind>=int32(EView::Count) ||
		!Entry->TryGetNumberField(TEXT("crc"),Crc) ||
		!Entry->TryGetStringField(TEXT("jpg"),Compressed) || Compressed.Len()>699052 ||
		!FBase64::Decode(Compressed,Image->Jpeg) || Image->Jpeg.IsEmpty() ||
		FCrc::MemCrc32(Image->Jpeg.GetData(),Image->Jpeg.Num())!=Crc || !IsFlightPrint(Image->Jpeg))
	{
		return nullptr;
	}
	Image->View = EView(Kind);
	return Image;
}

UTexture2D* FSpaceFlightMemory::Develop() const
{
	if (UTexture2D* Preview = LastDisplay.Get()) { return Preview; }
	FImage Image;
	if (!IsFlightPrint(Jpeg) || !FImageUtils::DecompressImage(Jpeg.GetData(),Jpeg.Num(),Image)) { return nullptr; }
	UTexture2D* Texture = FImageUtils::CreateTexture2DFromImage(Image);
	LastDisplay = Texture;
	return Texture;
}

const TCHAR* FSpaceFlightMemory::Title() const
{
	using namespace SpaceTripCamera;
	switch (View)
	{
	case EView::Cabin: return TEXT("The window seat");
	case EView::Town: return TEXT("Just above the roofs");
	case EView::Above: return TEXT("The long climb");
	default: return TEXT("The curve of the world");
	}
}

const TCHAR* FSpaceFlightMemory::Reply(const uint32 Speaker) const
{
	return SpaceDayTrip::Lines::Photograph[int32(View)][Speaker%3u];
}
