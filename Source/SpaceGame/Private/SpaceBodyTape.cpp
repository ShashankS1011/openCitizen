#include "SpaceBodyTape.h"

#include "HAL/FileManager.h"
#include "Misc/App.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/ScopeLock.h"
#include "Serialization/Archive.h"

namespace
{
	FCriticalSection Guard;
	TUniquePtr<FArchive> File;
	TArray<uint8> Bytes;
	TMap<FString, uint16> Words;
	int32 StageId = 0;
	double Seconds = 0., Began = 0.;
	uint64 LastFrame = 0;
	FVector First = FVector::ZeroVector;
	bool bFirst = false;

	template <typename T> void Add(const T& V) { Bytes.Append(reinterpret_cast<const uint8*>(&V), sizeof(T)); }

	void Flush()
	{
		if (File && Bytes.Num()) { File->Serialize(Bytes.GetData(), Bytes.Num()); }
		Bytes.Reset();
	}

	void Shut()
	{
		Flush();
		if (File) { File->Close(); File.Reset(); }
		Words.Reset();
	}

	/** Each word once, as a record of its own. */
	uint16 Word(const FString& Text)
	{
		if (const uint16* Known = Words.Find(Text)) { return *Known; }
		const uint16 Id = static_cast<uint16>(Words.Num());
		Words.Add(Text, Id);
		const auto Plain = StringCast<ANSICHAR>(*Text.Left(250));
		Add(uint8('W')); Add(Id); Add(uint8(Plain.Length()));
		Bytes.Append(reinterpret_cast<const uint8*>(Plain.Get()), Plain.Length());
		return Id;
	}

	void AddPose(const SpaceBody::FPose& Pose)
	{
		for (const SpaceBody::FX& B : Pose.B)
		{
			const float P[3] = {float(B.T.X), float(B.T.Y), float(B.T.Z)};
			Add(P);
			const double Sign = B.R.W < 0. ? -32767. : 32767.;
			const int16 Q[4] = {int16(B.R.X*Sign), int16(B.R.Y*Sign), int16(B.R.Z*Sign), int16(B.R.W*Sign)};
			Add(Q);
		}
	}
}

bool SpaceBodyTape::On()
{
	static const bool bOn = FParse::Param(FCommandLine::Get(), TEXT("BodyTape"));
	return bOn;
}

void SpaceBodyTape::Stage(const int32 Id)
{
	if (!On()) { return; }
	FScopeLock Lock(&Guard);
	Shut();
	StageId = Id; bFirst = false; Seconds = 0.; LastFrame = 0;
	FString Folder;
	if (!FParse::Value(FCommandLine::Get(), TEXT("AutoQAShotDir="), Folder)) { return; }
	File.Reset(IFileManager::Get().CreateFileWriter(*(Folder / FString::Printf(TEXT("bodytape_%d.bin"), Id))));
	Add(uint32(0x50544231)); // "1BTP"
	Add(uint32(SpaceBody::Count)); Add(uint32(sizeof(SpaceBody::FInput))); Add(int32(Id));
	Flush();
}

FVector SpaceBodyTape::Origin(const FVector& At)
{
	FScopeLock Lock(&Guard);
	if (!bFirst) { bFirst = true; First = At; }
	return First;
}

void SpaceBodyTape::Put(const uint32 Who, const FString& Garment, const FString& Label, const SpaceBody::FInput& In, const SpaceBody::FPose& Before, const SpaceBody::FPose& After, const int32 Ago)
{
	FScopeLock Lock(&Guard);
	if (!File) { return; }
	if (GFrameCounter != LastFrame) { const double Now = FApp::GetCurrentTime(); if (LastFrame == 0) { Began = Now-In.Dt; } LastFrame = GFrameCounter; Seconds = Now-Began; } // (not a sum of what people were told: those looked at seldom are told more than a frame)
	const uint16 G = Word(Garment), L = Word(Label);
	Add(uint8('P')); Add(uint32(GFrameCounter-Ago)); Add(float(Seconds-Ago*In.Dt)); Add(Who); Add(G); Add(L);
	Add(In);
	AddPose(Before); AddPose(After);
	static double Written = 0.;
	if (Bytes.Num() > (4<<20) || FMath::Abs(Seconds-Written) > .5) { Written = Seconds; Flush(); File->Flush(); }
}

void SpaceBodyTape::Close()
{
	FScopeLock Lock(&Guard);
	Shut();
}
