%% plot_DI_LS_distribution.m
% 读取 DI_LS_all.mat，并绘制 LS1~LS3 的 DI 分布与直方图
clear; clc; close all;

%% 1. 读取 mat
matFile = 'DI_LS_all.mat';
S = load(matFile);

% 兼容：变量名不一定固定为 DI_LS_all
if isfield(S, 'DI_LS_all')
    DI_LS_all = S.DI_LS_all;
else
    fns = fieldnames(S);
    DI_LS_all = S.(fns{1});
end

%% 2. struct -> matrix，并按 Sample 序号排序
names = fieldnames(DI_LS_all);  % 例如 Sample1...Sample400
n = numel(names);

% 提取 Sample 后的数字用于排序
idxNum = zeros(n,1);
for i = 1:n
    tok = regexp(names{i}, '\d+', 'match');
    if ~isempty(tok)
        idxNum(i) = str2double(tok{end});
    else
        idxNum(i) = i; % 兜底
    end
end
[~, ord] = sort(idxNum);

M = zeros(n, 4); % 四列：LS0, LS1, LS2, LS3
for i = 1:n
    M(i,:) = DI_LS_all.(names{ord(i)});
end

% 只取 LS1~LS3（对应第2~4列）
DI = M(:, 2:4);   % n x 3

%% 3. 图1：DI 在 LS1~LS3 上的分布（条带图/散点横线）
figure('Name','DI distribution on LS1~LS3','Color','w');
hold on; grid on; box on;

% 用 '_' marker 做成"短横线"的效果，接近你图里的样式
for ls = 1:3
    y = ls * ones(n,1);
    plot(DI(:,ls), y, '_', 'MarkerSize', 12, 'LineWidth', 1.8, ...
        'DisplayName', sprintf('LS%d', ls));
end

xlabel('DI values');
ylabel('LS');
yticks(1:3);
yticklabels({'LS1','LS2','LS3'});
ylim([0.5 3.5]);
legend('Location','best');

%% 4. 图2：频率分布直方图（LS1~LS3 叠加）
figure('Name','Histogram of DI (LS1~LS3)','Color','w');
hold on; grid on; box on;

% 统一 bins（保证三组可比）
allDI = DI(:);
nbins = 30;
edges = linspace(min(allDI), max(allDI), nbins+1);

for ls = 1:3
    histogram(DI(:,ls), edges, ...
        'DisplayName', sprintf('LS%d', ls), ...
        'FaceAlpha', 0.45, 'EdgeAlpha', 0.6);
end

xlabel('DI value');
ylabel('Frequency');
legend('Location','best');

%% 5. （可选）保存图片
% outDir = pwd;
% saveas(figure(1), fullfile(outDir, 'DI_LS_strip.png'));
% saveas(figure(2), fullfile(outDir, 'DI_LS_hist.png'));
