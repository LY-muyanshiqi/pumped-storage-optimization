function [f1,f2,Npump,Nt,Nt2,L]=process(x,d,prov)
% 火电深度调峰碳排放计算
% 修改：支持多省份数据切换
% prov: 'shaanxi' / 'gansu' / 'qinghai' / 'ningxia'

%% 加载数据
if strcmp(prov, 'shaanxi')
    NH=load('hydro.txt');
    NW=load('wind.txt');
    NP=load('solar.txt');
    FH=load('FH.txt');
    Zpump=1400;
else
    NH=load([prov '_hydro.txt']);
    NW=load([prov '_wind.txt']);
    NP=load([prov '_solar.txt']);
    FH=load([prov '_fh.txt']);
    % 省份装机容量
    if strcmp(prov, 'gansu')
        Zpump=1400;
    elseif strcmp(prov, 'qinghai')
        Zpump=800;
    elseif strcmp(prov, 'ningxia')
        Zpump=600;
    else
        Zpump=1400;
    end
end
h=4;

%% 有抽蓄碳排放计算
Nh=NH(d,:);
Nw=NW(d,:);
Np=NP(d,:);
L=FH(d,:);
V=Zpump*h;
N=Nh+Nw+Np;
C(1)=0.5; C(25)=0.5;
for i=1:23
    C(i+1)=x(i);
end
for i=1:24
    if C(i+1)<=C(i) % 抽蓄发电
        Npump(i)=(C(i)-C(i+1))*V;
        if Npump(i)<Zpump*0.2
            Npump(i)=0;
            C(i+1)=C(i);
        end
        if Npump(i)>Zpump
            Npump(i)=Zpump;
            C(i+1)=C(i)-Npump(i)/V;
        end
    end
    if C(i+1)>C(i) % 抽水蓄能
        Npump(i)=(C(i)-C(i+1))*V/0.75;
        if Npump(i)>-Zpump*0.2
            Npump(i)=0;
            C(i+1)=C(i);
        end
        if Npump(i)<-Zpump
            Npump(i)=-Zpump;
            C(i+1)=C(i)-Npump(i)*0.75/V;
        end
    end
end

Nn=N+Npump;
Nt=L-Nn;
Zt_f=(max(Nt)-min(Nt))/0.7;
if Zt_f>max(Nt)
    Nt_b=0;
else
    Nt_b=max(Nt)-Zt_f;
end
f1=tanpafangjisuan(Zt_f,Nt_b,Nt);

%% 无抽蓄碳排放计算
Nn2=N;
Nt2=L-Nn2;
Zt_f2=(max(Nt2)-min(Nt2))/0.7;
if Zt_f2>max(Nt2)
    Nt_b2=0;
else
    Nt_b2=max(Nt2)-Zt_f2;
end
f2=tanpafangjisuan(Zt_f2,Nt_b2,Nt2);
