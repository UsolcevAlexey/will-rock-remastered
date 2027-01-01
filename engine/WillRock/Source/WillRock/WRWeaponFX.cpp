#include "WRWeaponFX.h"
#include "WRArsenal.h"
#include "ProceduralMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Camera/CameraComponent.h"
#include "Engine/World.h"
#include "Materials/MaterialInterface.h"

namespace
{
FLinearColor Hue(int32 W)
{
    if (W==WR::Medusa) return {.21f,.76f,1};
    if (W==WR::Acid) return {.35f,1,.045f};
    if (W==WR::Atomic) return {1,.78f,.21f};
    return {1,.32f,.048f};
}
}

bool UWRWeaponFX::Setup()
{
    if (bTriedSetup) return Mesh!=nullptr;
    bTriedSetup=true;
    Mesh=NewObject<UProceduralMeshComponent>(GetOwner());
    Mesh->SetAbsolute(true,true,true);
    Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Mesh->SetCastShadow(false);
    Mesh->SetCanEverAffectNavigation(false);
    Mesh->RegisterComponent();
    int32 Index=0;
    for (const TCHAR* Name:{TEXT("M_Smoke"),TEXT("M_Fire"),TEXT("M_Case")})
    {
        const auto Path=FString::Printf(TEXT("/Game/Reference/WeaponFX18/%s.%s"),Name,Name);
        auto* Mat=LoadObject<UMaterialInterface>(nullptr,*Path);
        if (!Mat)
        {
            Mesh->DestroyComponent();
            Mesh=nullptr;
            return false;
        }
        Mesh->SetMaterial(Index++,Mat);
    }
    for (int I=0; I<2; ++I)
    {
        auto* Light=NewObject<UPointLightComponent>(GetOwner());
        Light->SetAbsolute(true,true,true);
        Light->SetIntensity(0);
        Light->SetCastShadows(false);
        Light->SetAttenuationRadius(I ? 570 : 265);
        Light->RegisterComponent();
        Lamps.Add(Light);
    }
    return true;
}

void UWRWeaponFX::FLayer::Reset()
{
    Points.Reset(); Normals.Reset(); Colors.Reset(); UV.Reset();
}
void UWRWeaponFX::FLayer::Quad(FVector Center,FVector X,FVector Y,FColor Tint,int32 Tile)
{
    const FVector N=FVector::CrossProduct(X,Y).GetSafeNormal();
    for (int I=0; I<4; ++I)
    {
        const bool R=I==1 || I==2, B=I>=2;
        Points.Add(Center+(R?X:-X)+(B?Y:-Y));
        Normals.Add(N);
        Colors.Add(Tint);
        UV.Emplace((Tile%4+(R?.99f:.01f))*.25f,(Tile/4+(B?.99f:.01f))*.25f);
    }
}

void UWRWeaponFX::FLayer::Upload(UProceduralMeshComponent* Target,int32 Section)
{
    if (Points.IsEmpty())
    {
        if (bShown) Target->SetMeshSectionVisible(Section,false);
        bShown=false;
        return;
    }
    const bool Grow=Points.Num()>Capacity;
    if (Grow) Capacity=FMath::RoundUpToPowerOfTwo(Points.Num());
    // Degenerate padding keeps the index buffer stable as particles expire.
    while (Points.Num()<Capacity)
    {
        Points.Add(Points[0]+FVector::ZeroVector);
        Normals.Add(FVector::UpVector); Colors.Add(FColor::Black); UV.Add(FVector2D::ZeroVector);
    }
    if (Grow)
    {
        TArray<int32> Indices;
        for (int I=0; I<Capacity; I+=4) Indices.Append({I,I+1,I+2,I,I+2,I+3});
        Target->CreateMeshSection(Section,Points,Indices,Normals,UV,Colors,{},false);
    }
    else Target->UpdateMeshSection(Section,Points,Normals,UV,Colors,{});
    if (!bShown || Grow) Target->SetMeshSectionVisible(Section,true);
    bShown=true;
}

void UWRWeaponFX::Pulse(int32 Index,const FVector& P,FLinearColor Color,float Power)
{
    if (!Setup()) return;
    Lamps[Index]->SetWorldLocation(P);
    Lamps[Index]->SetLightColor(Color);
    LampTime[Index]=Index ? .23f : .07f;
    LampPower[Index]=Power;
}

void UWRWeaponFX::Emit(int32 Tile,const FVector& P,const FVector& V,FLinearColor Color,
                       float Size,float Lifetime,float Growth,float Accel,float Drag,FVector Axis)
{
    if (Particles.Num()>=900) return;
    Particles.Add(FParticle{P,V,Axis,Color,0,Lifetime,Size,Growth,Drag,Accel,
        float(Rand.FRandRange(-UE_PI,UE_PI)),float(Rand.FRandRange(-2.f,2.f)),Tile});
}

void UWRWeaponFX::Muzzle(int32 W,const FVector& P,const FRotator& Aim)
{
    if (W==WR::Mine) return;
    const auto Color=Hue(W);
    const FVector F=Aim.Vector();
    const bool Gun=W==WR::Colt || W==WR::Lewis || W==WR::Shotgun || W==WR::Mini;
    const float Size=W==WR::Shotgun ? 46 : W==WR::Colt ? 22 : 32;
    Pulse(0,P,Color,Gun ? 1450 : 780);
    Emit(4,P,F*54,Color,Size,.085f,90);
    Emit(5,P,F*106,FLinearColor(1,.86f,.54f),Size*.6f,.064f);
    if (Gun)
    {
        // A short puff travels with the shot. Residual smoke leaves the hot
        // barrel more slowly and keeps drifting after the player turns.
        if (auto* Cam=GetOwner()->FindComponentByClass<UCameraComponent>())
        {
            Vent=Aim.UnrotateVector(P-Cam->GetComponentLocation());
            Heat=FMath::Min(1.f,Heat+.48f);
            WispTime=.075f;
        }
        const bool Shell=W==WR::Shotgun;
        for (int I=0; I<(Shell?11:6); ++I)
            Emit(I%4,P+F*(I*.65f),F*Rand.FRandRange(18.f,115.f)+Rand.VRand()*10,
                FLinearColor(.71f,.74f,.78f,.28f),Rand.FRandRange(4.f,9.f),Rand.FRandRange(.52f,1.12f),33,86,3.8f);
        for (int I=0; I<5; ++I)
            Emit(6,P,F*370+Rand.VRand()*124,Color,8,.105f,0,-230,2);
    }
}

void UWRWeaponFX::Eject(int32 W,const FVector& Port,const FRotator& Aim)
{
    const bool Shell=W==WR::Shotgun;
    const FVector Right=FRotationMatrix(Aim).GetUnitAxis(EAxis::Y);
    Cases.Add(FCase{Port+Right*3,Right*160+FVector(0,0,131)+Rand.VRand()*48,
        0,float(Rand.FRandRange(480.f,970.f)),float(Rand.FRandRange(0.f,360.f)),Shell?6.f:3.2f,Shell?.92f:.53f,Shell});
}

void UWRWeaponFX::Trail(int32 W,const FVector& From,const FVector& To)
{
    if (W==WR::Mine) return;
    const FVector Delta=To-From;
    const float Length=Delta.Size();
    if (Length<.1f) return;
    FLinearColor Color=Hue(W);
    if (W==WR::Medusa)
    {
        const auto Dir=Delta.GetSafeNormal();
        for (float S=0; S<Length; S+=180)
        {
            const float D=FMath::Min(180.f,Length-S);
            Emit(9,From+Dir*(S+.5f*D),FVector::ZeroVector,Color,D*1.25f,.25f,0,0,0,Dir);
        }
        return;
    }
    const int N=FMath::Clamp(FMath::CeilToInt(Length/22),1,18);
    for (int I=1; I<=N; ++I)
    {
        const FVector P=From+Delta*(float(I)/N);
        Emit(W==WR::Acid?8:5,P,Rand.VRand()*13,Color,W==WR::Bow ? 10 : 21,.18f,-24);
        if (W==WR::Acid)
            Emit(8,P,Rand.VRand()*45,Color,5,.36f,0,-360);
        else if (W!=WR::Bow)
            Emit(I%4,P,Rand.VRand()*14,FLinearColor(.55f,.53f,.52f,.39f),12,.58f,54,60,2);
    }
}

void UWRWeaponFX::Impact(int32 W,const FVector& P,const FVector& Normal)
{
    const auto C=Hue(W);
    const bool Blast=W==WR::Fireball || W==WR::Mine || W==WR::Atomic;
    const float Scale=W==WR::Atomic ? 1.65f : 1.f;
    if (Blast)
    {
        Pulse(1,P+Normal*25,C,26000*Scale);
        Emit(7,P,Normal*75,C,55,.48f,990*Scale);
        Emit(4,P,Normal*170,FLinearColor::White,290*Scale,.21f,240);
        for (int I=0; I<26; ++I)
        {
            const FVector V=(Rand.VRand()+Normal*.73f)*Rand.FRandRange(128.f,500.f)*Scale;
            Emit(5,P,V,C,94*Scale,Rand.FRandRange(.2f,.48f),160,120,3);
            Emit(I%4,P,V,FLinearColor(.24f,.21f,.18f,.77f),40,1.37f,180,185,3);
        }
    }
    const bool Acid=W==WR::Acid, Stone=W==WR::Medusa;
    if (Stone || Acid)
        Emit(7,P,Normal*23,C,14,.32f,250);
    for (int I=0; I<(Blast ? 40 : Stone || Acid ? 24 : 6); ++I)
    {
        const FVector V=(Normal+Rand.VRand())*Rand.FRandRange(74,Blast?580:240);
        Emit(Stone?10:Acid?8:6,P,V,Stone?FLinearColor(.54f,.65f,.71f):C,
            Stone?12:Acid?6:11,Rand.FRandRange(.13f,.5f),0,-680,1.4f);
    }
    if (!Acid && !Stone)
        Emit(2,P,Normal*26,FLinearColor(.64f,.57f,.45f,.6f),6,.46f,61,55);
}

void UWRWeaponFX::AdvanceBrass(float Dt)
{
    for (int I=Cases.Num()-1; I>=0; --I)
    {
        auto& B=Cases[I];
        B.Age+=Dt;
        if (B.Age>1.3f) { Cases.RemoveAtSwap(I); continue; }
        B.V.Z-=980*Dt;
        const FVector End=B.P+B.V*Dt;
        FHitResult Hit;
        if (GetWorld()->LineTraceSingleByChannel(Hit,B.P,End,ECC_Visibility,FCollisionQueryParams(NAME_None,false,GetOwner())))
        {
            B.P=Hit.ImpactPoint+Hit.ImpactNormal*B.Radius;
            B.V=B.V.MirrorByVector(Hit.ImpactNormal)*.36f;
            B.Spin*=.42f;
        }
        else B.P=End;
        const FRotationMatrix Rot(FRotator(B.Age*B.Spin,B.Yaw,0));
        const FVector A=Rot.GetUnitAxis(EAxis::X)*B.Length*.5f;
        for (int J=0; J<8; ++J)
        {
            auto Edge=[&](float Angle){return Rot.TransformVector(FVector(0,FMath::Sin(Angle),FMath::Cos(Angle))*B.Radius);};
            const FVector L=Edge(J*PI/4),R=Edge((J+1)*PI/4);
            const FVector Center=B.P+(L+R)*.5f;
            Brass.Quad(Center+A*.16f,A*.84f,(R-L)*.5f,B.bShell ? FColor(154,18,8) : FColor(198,107,30),0);
            Brass.Quad(Center-A*.84f,A*.16f,(R-L)*.5f,FColor(248,174,60),0);
        }
    }
}

void UWRWeaponFX::Advance(float Dt)
{
    if (Particles.IsEmpty() && Cases.IsEmpty() && !Mesh) return;
    if (!Setup()) return;
    auto* Cam=GetOwner()->FindComponentByClass<UCameraComponent>();
    if (!Cam) return;
    const FVector Eye=Cam->GetComponentLocation();
    if (Heat>0)
    {
        Heat=FMath::Max(0.f,Heat-Dt*1.1f);
        WispTime-=Dt;
        if (WispTime<=0)
        {
            const FVector Tip=Cam->GetComponentTransform().TransformPosition(Vent);
            const FVector Drift=Cam->GetForwardVector()*9+FVector(0,0,18)+Rand.VRand()*6;
            Emit(Rand.RandRange(0,3),Tip,Drift,FLinearColor(.73f,.77f,.81f,.15f*Heat),
                3.f,.68f,24.f,60.f,1.8f);
            WispTime+=.058f;
        }
    }
    for (int I=0; I<2; ++I)
    {
        Lamps[I]->SetIntensity(LampPower[I]*FMath::Square(LampTime[I]/(I?.23f:.07f)));
        LampTime[I]=FMath::Max(0.f,LampTime[I]-Dt);
    }
    Smoke.Reset(); Fire.Reset(); Brass.Reset();
    AdvanceBrass(Dt);
    for (int I=Particles.Num()-1; I>=0; --I)
    {
        auto& T=Particles[I];
        if (T.Age>=T.Lifetime) { Particles.RemoveAtSwap(I); continue; }
        const float U=T.Age/T.Lifetime;
        const FVector View=(Eye-T.P).GetSafeNormal();
        const bool Beam=T.Tile==9, Spark=T.Tile==6;
        FVector X=Beam ? T.Axis : Spark ? T.V.GetSafeNormal() :
            Cam->GetRightVector()*FMath::Cos(T.Angle)+Cam->GetUpVector()*FMath::Sin(T.Angle);
        const FVector Y=(X^View).GetSafeNormal();
        const float Half=.5f*(T.Diameter+T.Growth*T.Age);
        FLinearColor Color=T.Tint;
        Color.A*=1-U*U;
        const bool Soft=T.Tile<4 || T.Tile==10;
        (Soft ? Smoke : Fire).Quad(T.P,X*Half,Y*(Beam ? 9.f : Spark ? Half*.32f : Half),Color.ToFColor(false),T.Tile);
        T.Age+=Dt;
        T.V*=FMath::Exp(-T.Drag*Dt);
        T.V.Z+=T.Accel*Dt;
        T.Angle+=T.Spin*Dt;
        T.P+=T.V*Dt;
        if (T.Tile<4) T.P+=FVector(FMath::Sin(T.Angle+U*6),FMath::Cos(T.Angle+U*6),0)*Dt*14;
    }
    Smoke.Upload(Mesh,0); Fire.Upload(Mesh,1); Brass.Upload(Mesh,2);
}
