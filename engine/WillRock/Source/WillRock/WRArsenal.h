#pragma once

// Pure simulation. The editor and standalone regression tests use the same clock.
namespace WR
{
enum Weapon { None, Shovel, Colt, Shotgun, Lewis, Bow, Fireball, Acid, Medusa, Mini, Mine, Atomic, Count };
enum Action { Idle, Run, Shoot, Down, Up, Reload, Tactical, Prepare, EmptyDown,
              SpinUp, SpinDown, EmptyBelt, Alternate, Feed, Wait, Actions };
enum Event { Pose, Discharge, Casing, Seat, Refilled };
inline constexpr Weapon Order[] = {Shovel,Colt,Shotgun,Lewis,Bow,Acid,Fireball,Medusa,Mini,Mine,Atomic};
inline constexpr const char* Clips[] = {
    "IDLE","RUN","SHOOT","TAKE_OFF","PUT_ON","RECHARGE","FORCE_RECHARGE",
    "PREPARE_TO_SHOOT","TAKE_OFF_EMPTY","START_SHOOT","STOP_SHOOT","SHELLS_FINISHED",
    "IDLE_1","LOAD_ROCKET","WAITING_TO_SHOOT"
};

struct Spec
{
    const char* Folder;
    const char* Label;
    const char* Audio;
    int Capacity, Reserve;
    double Release; // Fraction of SHOOT. Negative means fire on entry.
    int Milliseconds[Actions];
};

// Source template durations, independent of the FBX sampling rate. Counts are
// range inventory. A negative reserve denotes unlimited pistol ammunition.
inline constexpr Spec Table[] = {
    {},
    {"Shovel73","SHOVEL","shovel",0,0,13./21,{2000,1000,700,430,430}},
    {"FP87","COLT","colt",14,-1,-1,{1000,1000,150,660,660,2230,2230,130}},
    {"Shotgun74","SHOTGUN","shotgun",6,42,3./29,{1300,1000,1000,500,500,2000,0,0,0,0,0,0,900}},
    {"Machine75","LEWIS","machinegun",100,0,-1,{2000,1000,100,910,910}},
    {"Crossbow76","CROSSBOW","crossbow",7,28,1./5,{2000,1000,166,630,1430,3166,1666,1400,630}},
    {"Bazooka79","FIREBALL","basooka",20,0,-1,{2000,1000,600,500,560}},
    {"Acid80","ACID","acidgun",10,40,3./17,{2000,1000,560,930,930,2660,2660,0,930}},
    {"Medusa81","MEDUSA","medusa",5,20,9./28,{2000,1000,1600,500,500,2400,0,0,0,0,0,0,1700}},
    {"Minigun78","MINIGUN","minigun",100,300,-1,{1996,1000,100,966,966,2833,2860,0,0,500,833,160}},
    {"Bomb77","GRENADE","bomb",5,0,59./67,{2000,1000,1800,1230,1233,1230,0,0,500}},
    {"Atomic82","ATOMIC","atomicgun",4,12,4./30,{2000,1100,1000,800,800,3800,3800,460,800,0,0,0,0,1000,100}}
};
static_assert(sizeof(Table)/sizeof(Spec)==Count);
static_assert(sizeof(Clips)/sizeof(*Clips)==Actions);

struct Input
{
    bool Attack=false, ReloadPressed=false, Moving=false;
};

struct Arsenal
{
    Weapon Active=Colt, Wanted=Colt;
    Action State=Idle;
    int Loaded[Count]={}, Spare[Count]={};
    bool Available[Count]={};
    double Time=0;
    int RestCycles=0;
    bool QueuedReload=false, Released=false, Legacy=false;

    Arsenal()
    {
        for (Weapon W:Order)
        {
            Loaded[W]=Table[W].Capacity;
            Spare[W]=Table[W].Reserve;
        }
    }

    bool Usable(Weapon W) const
    {
        return Available[W] && (W==Shovel || Loaded[W]>0 || Spare[W]!=0);
    }

    void Select(Weapon W)
    {
        if (W>None && W<Count && Usable(W)) Wanted=W;
    }

    void Cycle(int Direction)
    {
        int Index=0;
        while (Order[Index]!=Wanted) ++Index;
        for (int I=1; I<Count; ++I)
        {
            Index=(Index+Direction+Count-1)%(Count-1);
            if (Usable(Order[Index])) { Wanted=Order[Index]; return; }
        }
    }

    double Duration() const { return Table[Active].Milliseconds[State]*.001; }
    bool CanReload() const
    {
        return Spare[Active]!=0 && Loaded[Active]<Table[Active].Capacity && Table[Active].Milliseconds[Reload];
    }
    bool Free() const { return State==Idle || State==Run || State==Alternate; }
    bool Reloading() const { return State==Reload || State==Tactical; }

    template<class Sink>
    void Advance(double Dt,Input Keys,Sink Emit)
    {
        if (Keys.ReloadPressed && CanReload() && !Reloading()) QueuedReload=true;
        auto Fire=[&]()
        {
            if (Active!=Shovel) --Loaded[Active];
            Released=true;
            Emit(Discharge);
        };
        auto Play=[&](Action Next)
        {
            Time=0;
            State=Next;
            Released=false;
            if (Next!=Idle) RestCycles=0;
            if (Reloading() || Next==Down || Next==EmptyDown) QueuedReload=false;
            Emit(Pose);
            if (Next==Shoot && Table[Active].Release<0) Fire();
        };
        auto Choose=[&]()
        {
            if (!Usable(Active) && Wanted==Active) Wanted=Colt;
            if (Wanted!=Active)
                Play(!Loaded[Active] && Table[Active].Milliseconds[EmptyDown] ? EmptyDown : Down);
            else if ((!Loaded[Active] || QueuedReload) && CanReload())
                Play(Loaded[Active] && Table[Active].Milliseconds[Tactical] ? Tactical : Reload);
            else if (Keys.Attack && (Active==Shovel || Loaded[Active]))
                Play(Active==Mini ? SpinUp : Active==Atomic ? Prepare : Shoot);
            else if (Keys.Moving && State!=Run) Play(Run);
            else if (!Keys.Moving && State!=Idle && State!=Alternate) Play(Idle);
        };
        if (Free()) Choose();
        if (State==Wait && (Wanted!=Active || !Keys.Attack))
        {
            if (Wanted!=Active) Play(Down);
            else Play(Shoot);
        }
        // Carry sub-frame remainders across short automatic cycles. Bound work
        // on a long stall instead of emitting an entire belt in a single frame.
        double Left=Dt>.25 ? .25 : Dt;
        while (Left>1.e-9)
        {
            const double Span=Duration(), Before=Time;
            const double Step=Left<Span-Time ? Left : Span-Time;
            Left-=Step;
            Time+=Step;
            auto Crossed=[&](double Fraction){return Before<Span*Fraction && Time>=Span*Fraction;};
            if (State==Shoot)
            {
                const double Mark=Legacy && Active==Medusa ? 9./49 : Table[Active].Release;
                if (!Released && Crossed(Mark)) Fire();
                if ((Active==Shotgun && Crossed(16./29)) ||
                    ((Active==Colt || Active==Lewis || Active==Mini) && Crossed(.5))) Emit(Casing);
            }
            if (Active==Atomic && State==Reload && Crossed(73./114)) Emit(Seat);
            if (Span-Time>1.e-9) break;
            Time=0;
            if (State==Down || State==EmptyDown)
            {
                Active=Usable(Wanted) ? Wanted : Colt;
                Wanted=Active;
                Play(Up);
                continue;
            }
            if (Reloading() && Active!=Mine)
            {
                int& Pool=Spare[Active];
                int Amount=Table[Active].Capacity-Loaded[Active];
                if (Pool>=0)
                {
                    if (Pool<Amount) Amount=Pool;
                    Pool-=Amount;
                }
                Loaded[Active]+=Amount;
                Emit(Refilled);
            }
            const bool Stay=Wanted==Active;
            if (State==Idle || State==Run)
            {
                if (State==Idle && Table[Active].Milliseconds[Alternate] &&
                    ++RestCycles>=(Active==Shotgun ? 6 : 1)) Play(Alternate);
            }
            else if (Active==Mini && (State==SpinUp || State==Shoot))
            {
                if (!Loaded[Mini]) Play(EmptyBelt);
                else Play(Stay && Keys.Attack && !QueuedReload ? Shoot : SpinDown);
            }
            else if (State==EmptyBelt) Play(SpinDown);
            else if (Active==Atomic && (State==Prepare || State==Wait))
            {
                if (!Stay) Play(Down);
                else Play(Keys.Attack ? Wait : Shoot);
            }
            else if (State==Shoot && Active==Colt) Play(Prepare);
            else if (State==Shoot && Active==Bow && Loaded[Bow]) Play(Prepare);
            else if (State==Shoot && Active==Atomic && Loaded[Atomic]) Play(Feed);
            else if (State==Shoot && Active==Mine && Loaded[Mine] && Stay) Play(Reload);
            else if (State==Alternate) Play(Idle);
            else Choose();
        }
    }
};
}
