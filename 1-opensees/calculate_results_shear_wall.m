close all; clear; clc;
%% 0 代码目录
mainFile = 'postprocess_results_shear_wall';
codePath = fileparts(which(mainFile));
addpath(codePath);
rehash;
%% 1 初始化
resultsPath = 'E:\wcy\Test - 足尺RC剪力墙\剪力墙不确定性分析\Simulation\1-opensees\Results';
Ntotal      = 400;

missingFile = fullfile(codePath, 'missing_DONE.csv');  
flagFile    = 'DONE.csv';                     

%% 2 生成 missing_DONE.csv
missingDone = {};  
kk = 0;

for n = 1:Ntotal
    WallName = sprintf('Sample%d', n);
    foldwall = fullfile(resultsPath, WallName);

    doneCsv = fullfile(foldwall, flagFile);

    if ~exist(doneCsv, 'file')
        kk = kk + 1;
        missingDone{kk,1} = WallName; 
    end
end


if isempty(missingDone)
    fid = fopen(missingFile, 'w'); fclose(fid);
else
    writecell(missingDone, missingFile);
end

fprintf('[info] missing count = %d, saved: %s\n', numel(missingDone), missingFile);

%% 3 初始化结果结构体
LSidx_all  = struct();
DI_LS_all  = struct();

%% 4 主循环：Sample1~Sample400
for n = 1:Ntotal
    WallName     = sprintf('Sample%d', n);
    foldwallname = fullfile(resultsPath, WallName);

    % ---- 跳过未 done ----
    if ismember(WallName, missingDone)
        continue;
    end

    % ---- 始终回到代码目录，确保函数可见（按你原本思路）----
    cd(codePath);

    try
        % 1) 提取数据
        extractDataMatFile(foldwallname, WallName);

        % 2) 提取 LS 索引
        LSidx = LSExtract(foldwallname, WallName);
        LSidx_all.(WallName) = LSidx;

        % 3) 若 LS 无效则跳过 DI
        if any(isnan(LSidx))
            continue;
        end

        % 4) 计算 DI
        DI_LS = DICalculate(foldwallname, WallName, LSidx);
        DI_LS_all.(WallName) = DI_LS;

        fprintf('[ok] %s\n', WallName);

    catch ME
        fprintf('[error] %s: %s\n', WallName, ME.message);
        continue;
    end
end

%% 5 保存
cd(resultsPath);
save('LSidx.mat',  'LSidx_all');
save('DI_LS.mat',  'DI_LS_all');
fprintf('[info] saved LSidx.mat and DI_LS.mat in %s\n', resultsPath);
