%% plot_DI_LS_distribution.m
% 读取 DI_LS_all.mat，并绘制 LS1~LS3 的 DI 分布与直方图
clear; clc; close all;

%% 1. 读取 mat

cd(fileparts(mfilename('fullpath')));
resultfile = 'Results_1200';
cd(resultfile);
%%
matFile = 'DI_LS.mat';
S = load(matFile);

% 兼容：变量名不一定固定为 DI_LS_all
if isfield(S, 'DI_LS_all')
    DI_LS_all = S.DI_LS_all;
else
    fns = fieldnames(S);
    DI_LS_all = S.(fns{1});
end

%% 2. struct -> matrix（不假设 400 个），并排序与剔除无效样本
names = fieldnames(DI_LS_all);
n0 = numel(names);

% 提取 Sample 后的数字用于排序（若提取失败就按原顺序）
idxNum = nan(n0,1);
for i = 1:n0
    tok = regexp(names{i}, '\d+', 'match');
    if ~isempty(tok)
        idxNum(i) = str2double(tok{end});
    else
        idxNum(i) = i;
    end
end
[~, ord] = sort(idxNum);

% 逐个样本读取，过滤掉：非数值、尺寸不对、全 NaN 等
M = nan(n0, 4);           % 预分配，最后再裁剪
keep = false(n0, 1);

for k = 1:n0
    fn = names{ord(k)};
    v = DI_LS_all.(fn);

    % v 必须是数值 1x4 或 4x1
    if ~isnumeric(v)
        continue;
    end
    v = v(:)'; % 强制转为 1xN

    if numel(v) ~= 4
        continue;
    end

    % 如果 4 个都是 NaN，认为该 sample 无效，跳过
    if all(isnan(v))
        continue;
    end

    M(k,:) = v;
    keep(k) = true;
end

M = M(keep, :);  % 只保留有效 sample
n = size(M,1);

fprintf('total fields = %d, valid samples = %d\n', n0, n);

% 只取 LS1~LS3（对应第2~4列）
DI = M(:, 2:4);  % n x 3

%% 2.5 (新增) 剔除异常值
% 方法选择：
% 'quartiles' (推荐): 使用四分位距法 (Q1-1.5*IQR, Q3+1.5*IQR)，适合一般数据
% 'mean'            : 使用 3倍标准差法 (Mean +/- 3*Std)，适合严格正态分布
outlierMethod = 'quartiles'; 
thresholdFactor = 3.0;
fprintf('\n--- Processing Outliers (%s) ---\n', outlierMethod);
for col = 1:3
    dataCol = DI(:, col);
    
    % 计算异常值索引
    % 注意：isoutlier 会自动忽略 NaN，不会报错
    idxOut = isoutlier(dataCol, 'quartiles','ThresholdFactor', thresholdFactor);
    
    % 统计数量
    numOut = sum(idxOut);
    if numOut > 0
        fprintf('LS%d: Detected and removed %d outliers.\n', col, numOut);
        
        % 将异常值置为 NaN (后续画图代码会自动过滤 NaN)
        DI(idxOut, col) = NaN;
    else
        fprintf('LS%d: No outliers found.\n', col);
    end
end

%% 3. 图1：DI 在 LS1~LS3 上的分布（条带图/横线散点），NaN 自动剔除
figure('Name','DI distribution on LS1~LS3','Color','w','Position', [100, 100, 1280, 720]);
hold on; grid on; box on;

for ls = 1:3
    x = DI(:, ls);
    x = x(~isnan(x));      % 该 LS 的有效值
    y = ls * ones(numel(x), 1);
    plot(x, y, '.', 'MarkerSize', 12, 'LineWidth', 1.8, ...
        'DisplayName', sprintf('LS%d', ls));
end

xlabel('DI Values');
ylabel('LS');
yticks(1:3);
% yticklabels({'ls1','ls2','ls3'});
ylim([0.5 3.5]);
set(gca, 'FontName','times new roman', 'FontSize',20, 'LineWidth', 1.5);
% legend('location','best');

%% 4. 图2：频率分布直方图（LS1~LS3 叠加），bins 用全体有效值确定
figure('Name','Histogram of DI (LS1~LS3)','Color','w','Position', [100, 100, 1280, 720]);
hold on; grid on; box on;

allDI = DI(:);
allDI = allDI(~isnan(allDI));
if isempty(allDI)
    warning('no valid di values for ls1~ls3');
else
    nbins = 40;
    edges = linspace(min(allDI), max(allDI), nbins+1);

    for ls = 1:3
        x = DI(:, ls);
        x = x(~isnan(x));
        if isempty(x)
            continue;
        end
        histogram(x, edges, ...
            'DisplayName', sprintf('LS%d', ls), ...
            'FaceAlpha', 0.45, 'EdgeAlpha', 0.6);
    end

    xlabel('DI Values');
    ylabel('Frequency');
    legend('location','best');
    set(gca, 'FontName','times new roman', 'FontSize',20, 'LineWidth', 1.5);
end
%% 5. （可选）保存图片
% outDir = pwd;
% saveas(figure(1), fullfile(outDir, 'DI_LS_strip.png'));
% saveas(figure(2), fullfile(outDir, 'DI_LS_hist.png'));
