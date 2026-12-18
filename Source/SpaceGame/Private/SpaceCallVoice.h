#pragma once

#include <algorithm>
#include <cmath>
#include <cstdint>

// Voice packs store mono signed little-endian samples at 24 kHz.
// Gentle band limiting and compression for the personal receiver. Derive
// the meter from the actual output in 10 ms windows, including pauses.
namespace SpaceCallVoice
{
struct FVoice
{
	int Cast;
	float Pitch;
	FVoice(std::uint32_t Seed, bool Higher)
	{
		const auto Mix = (Seed ^ (Seed >> 16)) * 2654435761u;
		Cast = (Higher ? 0 : 4) + static_cast<int>(Mix >> 30);
		Pitch = .961f + .078f * float((Mix >> 10) & 255u) / 255.f;
	}
};

template<typename FWindow>
inline void Filter(std::uint8_t* Bytes, int Size, FWindow Add)
{
	float Bass = 0.f, A = 0.f, B = 0.f, Power = 0.f;
	int Count = 0;
	for (int I = 0; I + 1 < Size; I += 2)
	{
		const int Raw = Bytes[I] | (int(Bytes[I + 1]) << 8);
		const float Input = float(Raw >= 32768 ? Raw - 65536 : Raw) / 32768.f;
		Bass += .042f * (Input - Bass);
		A += .762f * (Input - Bass - A);
		B += .762f * (A - B);
		const float Signal = B * 1.34f;
		const float Output = Signal / (1.f + std::abs(Signal));
		const int Encoded = int(std::round(Output * 32767.f));
		Bytes[I] = std::uint8_t(Encoded);
		Bytes[I + 1] = std::uint8_t(std::uint16_t(Encoded) >> 8);
		Power += Output * Output;
		if (++Count == 240 || I + 3 >= Size)
		{
			Add(std::min(1.f, std::sqrt(Power/float(Count)) * 5.8f));
			Power = 0.f;
			Count = 0;
		}
	}
}
}

