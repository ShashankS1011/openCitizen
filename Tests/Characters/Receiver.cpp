#include "SpaceCallVoice.h"
#include "SpaceVisitPace.h"
#include <array>
#include <cassert>
#include <cstdio>
#include <vector>

using namespace SpaceVisit;
using Byte = std::uint8_t;

static void Walk(double Dt, double Gap)
{
	FVisit Visit;
	const double Start = Gap;
	int Stops = 0;
	double StopAt = 0.;
	for (double Time = 0.; Time < 125.; Time += Dt)
	{
		const auto State = Visit.Step(Dt,Gap,std::max(0.,Gap-156.),true);
		if (State == ECue::Here)
		{
			assert(!Stops && Gap > 145. && Gap < 187.);
			StopAt = Time;
			++Stops;
		}
		if (State == ECue::Leave)
		{
			assert(Stops == 1 && Time-StopAt >= 38.99 && Time-StopAt < 39.2);
			return;
		}
		assert(Visit.Speed >= 0. && Visit.Speed <= 166.);
		if (Stops) { assert(Visit.Speed < 1.); }
		Gap -= Visit.Speed * Dt;
		assert(Gap <= Start && Gap > 139.);
	}
	assert(false);
}

static std::vector<float> Levels(double Hz, double Gain)
{
	std::vector<Byte> Audio;
	for (int I = 0; I < 23992; ++I)
	{
		const auto Sample = int(std::round(Gain*32767.*std::cos(6.28318530718*I*Hz/24000.)));
		Audio.push_back(Byte(Sample));
		Audio.push_back(Byte(std::uint16_t(Sample) >> 8));
	}
	std::vector<float> Out;
	Audio.push_back(31);
	SpaceCallVoice::Filter(Audio.data(),int(Audio.size()),[&](float V)
	{
		assert(std::isfinite(V) && V >= 0.f && V <= 1.f);
		Out.push_back(V);
	});
	assert(Audio.back()==31 && Out.size()==100);
	return Out;
}

int main()
{
	for (double Dt : {1./240., 1./60., 1./30., .083, .09})
	{
		for (int Distance = 352; Distance <= 5500; Distance += 33) { Walk(Dt,Distance); }
	}
	FVisit Detour;
	for (int I = 0; I < 40; ++I) { assert(Detour.Step(.05,144.,900.,false)==ECue::Walk); }
	assert(Detour.Speed > 155.);
	assert(Detour.Step(.05,7000.,900.,false)==ECue::Leave);
	FVisit Intercept;
	assert(Intercept.Step(0.,160.,3000.,true)==ECue::Walk);
	assert(Intercept.Step(.03,160.,3000.,true)==ECue::Here);
	assert(Intercept.Step(.03,1800.,1200.,true)==ECue::Wait);
	assert(Intercept.Speed==0.);
	for (const auto Level : Levels(0.,0.)) { assert(Level==0.f); }
	assert(Levels(0.,1.).back() < .0001f);
	const auto Mid = Levels(905.,.125);
	assert(Mid[76]>.45f);
	assert(Levels(25.,.125)[76]<Mid[76]*.33f);
	assert(Levels(10900.,.125)[76]<Mid[76]*.58f);
	assert(Levels(2000.,1.)[0]==1.f);
	std::array<int,8> Count{};
	for (std::uint32_t I=0; I<65536; ++I)
	{
		const auto Seed = I * 8743577u;
		const SpaceCallVoice::FVoice Low(Seed,false), High(Seed,true);
		assert(Low.Pitch == High.Pitch && Low.Pitch >= .96f && Low.Pitch <= 1.04f);
		assert(Low.Cast==High.Cast+4 && High.Cast>=0 && Low.Cast<=7);
		++Count[High.Cast];
		++Count[Low.Cast];
	}
	for (const int N : Count) { assert(N>15000 && N<18000); }
	std::puts("781+ visits and arrivals, 65536 voices, 6 filter probes OK");
}

