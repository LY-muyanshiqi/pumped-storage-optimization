% 多省份 NSLDE 优化 — 精简版
% 只跑 NSLDE + 保存 A 矩阵，后处理交给 Python
clear; clc;
diary('nslde_run.log');
diary on;

fprintf('\n========== START: %s ==========\n', datestr(now));

provinces = {'ningxia', 'qinghai', 'gansu'};
Zpump_list = [600, 800, 1400];
h_val = 4;
core_number = 8;

for p_idx = 1:length(provinces)
    prov = provinces{p_idx};
    Zpump = Zpump_list(p_idx);

    fprintf('\n========== %s (Zpump=%dMW, cores=%d) ==========\n', prov, Zpump, core_number);

    NH = load([prov '_hydro.txt']);
    NW = load([prov '_wind.txt']);
    NP = load([prov '_solar.txt']);
    FH = load([prov '_fh.txt']);
    N = length(NH(:,1));
    fprintf('Days: %d\n', N);

    delete(gcp('nocreate'));
    parpool('local', core_number);

    fprintf('Running NSLDE...\n');
    tic;

    A = zeros(100, 27, N);
    parfor i = 1:N
        Nh = NH(i,:);
        Nw = NW(i,:);
        Np_val = NP(i,:);
        L = FH(i,:);
        A(:,:,i) = nslde(Nh, Nw, Np_val, L, Zpump, h_val);
    end
    elapsed = toc;
    fprintf('NSLDE done in %.1f min\n', elapsed/60);

    delete(gcp('nocreate'));

    % 直接保存 A 矩阵
    fprintf('Saving A matrix...\n');
    save([prov '_A_nslde.mat'], 'A', '-v7.3');
    fprintf('Saved: %s_A_nslde.mat\n', prov);

    % 简化的后处理：直接从 A 中提取 Pareto 前沿指标
    AA_mat = zeros(N, 27);
    solution = zeros(N, 23);
    Z_gain = zeros(N, 2);
    for i = 1:N
        [best_num] = compromise_solution(A(:,:,i));
        AA_mat(i,:) = A(best_num,:,i);
        solution(i,:) = A(best_num,1:23,i);
        Z_gain(i,1) = AA_mat(i,24);
        Z_gain(i,2) = AA_mat(i,25);
    end

    valid = sum(~isinf(Z_gain(:,1)));
    fprintf('Valid days: %d/%d\n', valid, N);

    % 保存结果
    save([prov '_solution.txt'], 'solution', '-ascii', '-double');
    save([prov '_z_gain.txt'], 'Z_gain', '-ascii', '-double');
    fprintf('Saved: %s_solution.txt, %s_z_gain.txt\n', prov, prov);
end

fprintf('\n========== ALL DONE: %s ==========\n', datestr(now));
diary off;
