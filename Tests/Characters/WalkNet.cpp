#include "SpaceWalkNet.h"

#include <cassert>
#include <chrono>
#include <cstdio>
#include <random>

using P = planet::Vec3d;

struct City
{
	std::vector<P> Sites;
	std::vector<std::vector<int>> Neighbours;
	FSpaceWalkNet Map;
	FSpaceWalkNet::FSearch Search;

	void Link(int A, int B)
	{
		Neighbours[A].push_back(B);
		Neighbours[B].push_back(A);
	}

	void Build()
	{
		Map.Build(static_cast<int>(Sites.size()), [&](int I){return Sites[I];},
			[&](int I) -> const std::vector<int>& {return Neighbours[I];});
	}
};

int main()
{
	City C;
	C.Build();
	assert(C.Map.Closest({}) == -1);
	assert(C.Map.Nearby({}, 3, 86.).empty());
	assert(C.Map.Route({}, {}, {}, {1}, C.Search).Nodes.empty());
	constexpr int Count = 118;
	C.Neighbours.resize(Count);
	std::mt19937 Gen(732);
	auto Coord = [&]() { return static_cast<double>(Gen()%6000); };
	P Centre(1.1e11, -4.4e11, 8.3e9);
	for (int I=0; I<Count; ++I)
	{
		C.Sites.push_back(Centre + P(Coord(),Coord(),(I%3)*300.));
		if (I>2 && I!=Count-1)
		{
			C.Link(I,I-3); // three floors
			C.Link(I, 3*static_cast<int>(Gen()%(I/3)) + I%3);
		}
	}
	C.Sites[3] = C.Sites[0]; // distinct nodes sharing a position
	C.Link(6,7); // one stair, leaving level two disconnected
	C.Build();
	assert(!C.Map.Connected(Count-1));
	assert(C.Map.SameIsland(0, 7) && !C.Map.SameIsland(0, 2));
	assert(!C.Map.SameIsland(Count-1, Count-1));
	assert(!C.Map.SameIsland(-1, 2) && !C.Map.SameIsland(0, Count));
	assert(C.Map.Closest(C.Sites[3]) == 0);
	assert(C.Map.Nearby(C.Sites[3],3,0.) == std::vector<int>({0,3}));
	assert(C.Map.Route({}, {}, {0}, {11}, C.Search).Expanded == 0);
	assert(C.Map.Route({}, {}, {Count-1}, {4}, C.Search).Nodes.empty());
	std::vector<std::vector<double>> Costs(Count,std::vector<double>(Count,1e12));
	for (int I=0; I<Count; ++I)
	{
		Costs[I][I]=0.;
		for (int J : C.Neighbours[I]) Costs[I][J]=planet::length(C.Sites[I]-C.Sites[J]);
	}
	for (int K=0; K<Count; ++K)
		for (int I=0; I<Count; ++I)
			for (int J=0; J<Count; ++J)
				Costs[I][J]=std::min(Costs[I][J],Costs[I][K]+Costs[K][J]);
	for (int I=0; I<Count-1; ++I)
	{
		for (int J=0; J<Count-1; ++J)
		{
			const auto Path = C.Map.Route(C.Sites[I], C.Sites[J],{I},{J}, C.Search);
			if (Costs[I][J] >= 1e12) {assert(Path.Nodes.empty()); continue;}
			assert(!Path.Nodes.empty());
			assert(Path.Nodes.front() == I && Path.Nodes.back() == J);
			assert(std::abs(Path.Length - Costs[I][J]) < 1e-6);
		}
	}
	for (int T=0; T<420; ++T)
	{
		const P From=Centre+P(Coord(),Coord(),Coord()*.15);
		const P To=Centre+P(Coord(),Coord(),Coord()*.15);
		std::vector<std::pair<double,int>> All;
		for (int I=0; I<Count-1; ++I) All.emplace_back(planet::length(C.Sites[I]-From),I);
		std::sort(All.begin(),All.end());
		const auto A = C.Map.Nearby(From,12,1880.);
		const auto B = C.Map.Nearby(To,9,1580.);
		assert(C.Map.Closest(From)==All.front().second);
		size_t N=0;
		for (const auto& [Distance,Id] : All)
		{
			if (Distance>1880. || N==12) break;
			assert(N<A.size() && A[N]==Id);
			++N;
		}
		assert(A.size()==N);
		const auto Path=C.Map.Route(From,To,A,B,C.Search);
		double Best=1e12;
		for (int I:A) for (int J:B)
			Best=std::min(Best,planet::length(From-C.Sites[I])+Costs[I][J]+planet::length(To-C.Sites[J]));
		if (Best==1e12) {assert(Path.Nodes.empty());}
		else {assert(std::abs(Path.Length-Best)<1.e-6);}
	}
	std::puts("13689 all-pairs checks and 420 multi-entrance routes passed");

	constexpr int Side=178;
	C.Neighbours.clear();
	C.Neighbours.resize(Side*Side);
	C.Sites.clear();
	for (int I=0; I<Side*Side; ++I)
	{
		C.Sites.push_back(Centre + P((I%Side)*500.,(I/Side)*500.,0.));
		if (I%Side) C.Link(I-1,I);
		if (I>=Side) C.Link(I-Side,I);
	}
	C.Build();
	const auto Start = std::chrono::steady_clock::now();
	int Expanded=0;
	for (int I=0; I<1000; ++I)
	{
		const int A=(static_cast<int>(Gen()%Side))*Side;
		const int B=A+Side-1;
		const P From=C.Sites[A], To=C.Sites[B];
		const auto Path = C.Map.Route(From,To,{C.Map.Closest(From)},{C.Map.Closest(To)},C.Search);
		assert(Path.Nodes.size()==Side && Path.Expanded==Side);
		Expanded+=Path.Expanded;
	}
	const auto Elapsed = std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-Start);
	std::printf("1000 crossings of %d nodes in %.2f ms, %.1f nodes expanded per route\n",
		Side*Side,Elapsed.count(),Expanded*.001);
}
