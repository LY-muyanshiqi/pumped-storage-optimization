% NSLDE 单省优化 (无并行)
% 用于 MATLAB batch 模式
clear; clc;

prov = 'ningxia';
Zpump = 600;
h_val = 4;

fprintf('\n========== %s (Zpump=%dMW, no parpool) ==========\n', prov, Zpump);

% 加载数据
NH = load([prov '_hydro.txt']);
NW = load([prov '_wind.txt']);
NP = load([prov '_solar.txt']);
FH = load([prov '_fh.txt']);
N = length(NH(:,1));
fprintf('Days: %d\n', N);

fprintf('Running NSLDE (serial)...\n');
tic;

A = zeros(100, 27, N);
for i = 1:N
    if mod(i, 50) == 1
        fprintf('  Day %d/%d (%.1f min)\n', i, N, toc/60);
    end
    Nh = NH(i,:);
    Nw = NW(i,:);
    Np_val = NP(i,:);
    L = FH(i,:);
    A(:,:,i) = nslde(Nh, Nw, Np_val, L, Zpump, h_val);
end
elapsed = toc;
fprintf('NSLDE done in %.1f min\n', elapsed/60);

% 折中解选择
fprintf('Selecting compromise solutions...\n');
AA_mat = zeros(N, 27);
solution = zeros(N, 23);
Z_gain = zeros(N, 2);
for i = 1:N
    best_num = compromise_solution(A(:,:,i));
    AA_mat(i,:) = A(best_num,:,i);
    solution(i,:) = A(best_num,1:23,i);
    Z_gain(i,1) = AA_mat(i,24);
    Z_gain(i,2) = AA_mat(i,25);
end

% 碳减排
fprintf('Computing carbon reduction...\n');
for i = 1:N
    [F1(i,:), F2(i,:), Npump(i,:), Nt(i,:), Nt2(i,:), L_out(i,:)] = process(solution(i,:), i, prov);
end
ce = F2(:,3) - F1(:,3);
CE = sum(ce) / 10000000;
fprintf('Carbon reduction: %.4f wan ton CO2\n', CE);

% 保存
save([prov '_opt_result.mat'], 'A', 'AA_mat', 'solution', 'Z_gain', ...
     'Npump', 'Nt', 'Nt2', 'ce', 'CE', '-v7.3');
save([prov '_solution.txt'], 'solution', '-ascii', '-double');
save([prov '_z_gain.txt'], 'Z_gain', '-ascii', '-double');
fprintf('Saved: %s\n', prov);
fprintf('\n========== DONE: %s ==========\n', datestr(now));
