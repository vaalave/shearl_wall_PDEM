clear; clc; close all
%% 0 抽样控制参数
Ntotal  = 400;          % 总样本数（建议=30*12=360，与你原来每组合30一致）
BaseSeed = 100;
rng(BaseSeed);


Trunc.eps_pos = 1e-12;  % 正值硬截断
% 不做分位数截断
Trunc.pL = 0.005;       % 分位数截断下限
Trunc.pU = 0.995;       % 分位数截断上限

HistBins = 8;

%% 1 数据库：所有随机变量分布类型+参数都在这里（新增变量优先改这里）
%     约定：每个变量都包含
%       .dist      分布类型  'lognormal'/'gamma'/'normal'/'uniform'
%       .para      分布参数  (含义由 .ptype 决定)
%       .ptype     参数类型  'ab'/'mu_std'/'mu_cov'
%       .bound     物理/规范边界
%% =========================================================

DB = struct();

% --- 1.1 材料等级集合（离散变量） ---
DB.Material.Concrete.values  = {'C30','C40','C50'};
DB.Material.Zong.values      = {'HRB400','HRB500'};
DB.Material.Gu.values        = {'HRB335','HRB400'};

% --- 1.2 混凝土（按等级） ---
DB.Concrete.C30.fc    = rvdef('lognormal',[3.28, 0.162],'ab',      [0, inf]);
DB.Concrete.C30.Ec    = rvdef('lognormal',[10.6, 0.129],'ab',      [0, inf]);
DB.Concrete.C30.epsc0 = rvdef('gamma',    [56.5, 3.2e-5],'ab',     [0, inf]);

DB.Concrete.C40.fc    = rvdef('lognormal',[3.71, 0.088],'ab',      [0, inf]);
DB.Concrete.C40.Ec    = rvdef('lognormal',[10.6, 0.083],'ab',      [0, inf]);
DB.Concrete.C40.epsc0 = rvdef('gamma',    [85.3, 2.2e-5],'ab',     [0, inf]);

DB.Concrete.C50.fc    = rvdef('lognormal',[3.90, 0.116],'ab',      [0, inf]);
DB.Concrete.C50.Ec    = rvdef('lognormal',[10.9, 0.169],'ab',      [0, inf]);
DB.Concrete.C50.epsc0 = rvdef('gamma',    [45, 4.2e-5],'ab',       [0, inf]);

% --- 1.3 钢筋（按等级；fy=均值+标准差；Es=均值+变异系数） ---
DB.Steel.HRB335.fy = rvdef('normal',[365.02, 18.25],'mu_std', [0, inf]);
DB.Steel.HRB335.Es = rvdef('normal',[200, 0.04],'mu_cov',    [0, inf]);

DB.Steel.HRB400.fy = rvdef('normal',[431.98, 19.44],'mu_std', [0, inf]);
DB.Steel.HRB400.Es = rvdef('normal',[200, 0.04],'mu_cov',    [0, inf]);

DB.Steel.HRB500.fy = rvdef('normal',[534.28, 20.84],'mu_std', [0, inf]);
DB.Steel.HRB500.Es = rvdef('normal',[200, 0.04],'mu_cov',    [0, inf]);

% --- 1.4 与材料无关参数（全局） ---
DB.Global.hoopspacing   = rvdef('normal', [0.10, 0.07], 'mu_cov', [0, 0.15]);   % m
DB.Global.EdgeSizeRatio = rvdef('uniform',[0.15, 0.25], 'ab',     [0.15, 0.25]);
DB.Global.AxialRatio    = rvdef('uniform',[0.10, 0.35], 'ab',     [0.10, 0.35]);

% --- 1.5 变量清单（新增变量就加一行） ---
% name        source      key
% source: 'concrete'/'zong'/'gu'/'global'
DB.VarList = {
    'fc',           'concrete', 'fc'
    'Ec',           'concrete', 'Ec'
    'epsc0',        'concrete', 'epsc0'
    'fyZong',       'zong',     'fy'
    'EsZong',       'zong',     'Es'
    'fyGu',         'gu',       'fy'
    'hoopspacing',  'global',   'hoopspacing'
    'EdgeSizeRatio','global',   'EdgeSizeRatio'
    'AxialRatio',   'global',   'AxialRatio'
};

MaterialVars = {'fc','Ec','epsc0','fyZong','EsZong','fyGu'}; % 材料相关：按组合画
GlobalVars   = {'hoopspacing','EdgeSizeRatio','AxialRatio'}; % 全局：全体画

%% 2 用 LHS 抽样材料等级（离散化），得到每条样本的材料组合
%    说明：这里是"LHS + 等概率分段离散化"，保证覆盖更均匀
%% =========================================================
Umat = lhsdesign(Ntotal, 3);   % 3个离散材料维度：混凝土/纵筋/箍筋

ConcreteGrade  = mapU2Discrete(Umat(:,1), DB.Material.Concrete.values);
SteelGradeZong = mapU2Discrete(Umat(:,2), DB.Material.Zong.values);
SteelGradeGu   = mapU2Discrete(Umat(:,3), DB.Material.Gu.values);

% 样本编号
AllTable = table();
AllTable.SampleID       = (1:Ntotal).';
AllTable.ConcreteGrade  = ConcreteGrade(:);
AllTable.SteelGradeZong = SteelGradeZong(:);
AllTable.SteelGradeGu   = SteelGradeGu(:);

%% 3 连续随机变量抽样：材料相关参数按组合分组LHS；global参数全体LHS
numVar   = size(DB.VarList,1);
VarNames = DB.VarList(:,1)';

SampleMatrix = zeros(Ntotal, numVar);

% --- 3.1 先把变量按 source 分成两类：global vs material-related ---
isGlobal = false(numVar,1);
for j = 1:numVar
    isGlobal(j) = strcmp(DB.VarList{j,2}, 'global');
end
idxGlobal = find(isGlobal);
idxMat    = find(~isGlobal);

% ---------- A) global 参数：对全体样本一次性做 LHS ----------
U_global = lhsdesign(Ntotal, numel(idxGlobal));

for k = 1:numel(idxGlobal)
    j = idxGlobal(k);
    name   = DB.VarList{j,1};
    source = DB.VarList{j,2};
    key    = DB.VarList{j,3};

    ucol = U_global(:,k);
    xcol = zeros(Ntotal,1);

    % global 变量 def 不随材料变化，可以只取一次
    def0 = getDefForOneSample(DB, source, key, ...
        AllTable.ConcreteGrade(1), AllTable.SteelGradeZong(1), AllTable.SteelGradeGu(1));

    for n = 1:Ntotal
        x = invMapOne(ucol(n), def0);

        % 截断 1：正值硬截断
        x = max(x, Trunc.eps_pos);

        % % 截断 2：分位数截断（uniform不做）
        % if ~strcmp(def0.dist,'uniform')
        %     [qL,qU] = distQuantile(def0, Trunc.pL, Trunc.pU);
        %     x = min(max(x, qL), qU);
        % end

        % 截断 3：物理/规范边界
        x = min(max(x, def0.bound(1)), def0.bound(2));

        xcol(n) = x;
    end

    AllTable.(name) = xcol;
    SampleMatrix(:,j) = xcol;
end

% ---------- B) 材料相关参数：按材料组合分组，在组内做 LHS ----------
[G, gC, gZ, gG] = findgroups(AllTable.ConcreteGrade, AllTable.SteelGradeZong, AllTable.SteelGradeGu);
nGroup = max(G);

for g = 1:nGroup
    mask = (G==g);
    nk = sum(mask);

    % 组内 LHS（只对材料相关变量）
    U_mat = lhsdesign(nk, numel(idxMat));

    % 该组材料等级（组内一致）
    cg = gC(g);
    sz = gZ(g);
    sg = gG(g);

    for k = 1:numel(idxMat)
        j = idxMat(k);
        name   = DB.VarList{j,1};
        source = DB.VarList{j,2};   % 'concrete'/'zong'/'gu'
        key    = DB.VarList{j,3};

        ucol = U_mat(:,k);
        xcol = zeros(nk,1);

        % 材料相关 def 组内一致，所以可以组内复用 def0
        def0 = getDefForOneSample(DB, source, key, cg, sz, sg);

        for n = 1:nk
            x = invMapOne(ucol(n), def0);

            % 截断 1：正值硬截断
            x = max(x, Trunc.eps_pos);

            % % 截断 2：分位数截断（uniform不做）
            % if ~strcmp(def0.dist,'uniform')
            %     [qL,qU] = distQuantile(def0, Trunc.pL, Trunc.pU);
            %     x = min(max(x, qL), qU);
            % end

            % 截断 3：物理/规范边界
            x = min(max(x, def0.bound(1)), def0.bound(2));

            xcol(n) = x;
        end

        % 写回总表（mask 对应 nk 行）
        AllTable.(name)(mask) = xcol;
        SampleMatrix(mask, j) = xcol;
    end
end

disp(AllTable(1:10,:))

% 输出单位可供opensees直接导入计算
printAllTable = AllTable;
printAllTable.fc = -printAllTable.fc;
printAllTable.epsc0 = -printAllTable.epsc0;
printAllTable.hoopspacing = printAllTable.hoopspacing.*1000;
printAllTable.EsZong = printAllTable.EsZong.*1000;


writetable(printAllTable, 'AllSamples.xlsx');

%% 对材料组合进行分组计数
% 分组
[G, ConcreteG, SteelZG, SteelGG] = findgroups( ...
    AllTable.ConcreteGrade, ...
    AllTable.SteelGradeZong, ...
    AllTable.SteelGradeGu);

% 计数
Count = splitapply(@numel, AllTable.SampleID, G);

% 汇总成表
ComboCount = table(ConcreteG, SteelZG, SteelGG, Count, ...
    'VariableNames', {'ConcreteGrade','SteelGradeZong','SteelGradeGu','Count'});

% 按数量排序（可选）
ComboCount = sortrows(ComboCount, 'Count', 'descend');

disp('各材料组合出现次数统计：')
disp(ComboCount)

% 单独查看指定组合：C30 + HRB400 + HRB335
idx = ComboCount.ConcreteGrade=="C30" & ...
      ComboCount.SteelGradeZong=="HRB400" & ...
      ComboCount.SteelGradeGu=="HRB335";

if any(idx)
    disp('指定组合 C30 + HRB400 + HRB335 的出现次数：')
    disp(ComboCount(idx,:))
else
    disp('指定组合 C30 + HRB400 + HRB335 未出现')
end

%% 4 画图
%    4.1 全体样本：全局变量（uniform边界严格）
%    4.2 指定组合：材料相关变量（红线用该组合的参数）
%% =========================================================

% 4.0 取值材料组合的柱状图
plotMaterialGradeBars(AllTable, {'ConcreteGrade','SteelGradeZong','SteelGradeGu'});

% 4.1 全局变量图（全体样本）
plotHistGlobal(AllTable, DB, GlobalVars, HistBins);

% 4.2 指定材料组合画材料相关变量
% % 展示最小数量的组合的取值
% [~,idxmin] = min(ComboCount.Count);
% 
% combo.ConcreteGrade  = ComboCount.ConcreteGrade(idxmin);
% combo.SteelGradeZong = ComboCount.SteelGradeZong(idxmin);
% combo.SteelGradeGu   = ComboCount.SteelGradeGu(idxmin);
% combo = ComboCount(idx,:);
% plotHistMaterialByCombo(AllTable, DB, combo, MaterialVars, HistBins);

showAllfig = 0;     % 展示所有材料组合的直方图
if showAllfig
    for ii = 1:length(ComboCount.Count)
        combo.ConcreteGrade  = ComboCount.ConcreteGrade(ii);
        combo.SteelGradeZong = ComboCount.SteelGradeZong(ii);
        combo.SteelGradeGu   = ComboCount.SteelGradeGu(ii);
        plotHistMaterialByCombo(AllTable, DB, combo, MaterialVars, HistBins);
    end
end

% KS检验
comboMask = AllTable.ConcreteGrade=="C30" & ...
            AllTable.SteelGradeZong=="HRB400" & ...
            AllTable.SteelGradeGu=="HRB335";

def_fc = DB.Concrete.C30.fc;
R_fc = checkSampleVsTheory(AllTable.fc(comboMask), def_fc, 'DoPlotCDF', true);

disp(R_fc)
disp(R_fc.QTable)

% 
R_ax = checkSampleVsTheory(AllTable.AxialRatio, DB.Global.AxialRatio);
disp(R_ax)
%% ========================= 本地函数 =========================
function def = rvdef(dist, para, ptype, bound)
    def = struct();
    def.dist  = lower(dist);
    def.para  = para;
    def.ptype = ptype;   % 'ab'/'mu_std'/'mu_cov'
    def.bound = bound;
end

function s = mapU2Discrete(u, values)
% LHS得到u∈(0,1)，按等概率分段映射到离散集合
    u = u(:);
    m = numel(values);
    edges = linspace(0,1,m+1);
    idx = discretize(u, edges);
    idx(idx<1) = 1; idx(idx>m) = m;
    s = string(values(idx));
end

function def = getDefForOneSample(DB, source, key, cg, sz, sg)
% 按样本材料等级从数据库取定义
    switch source
        case 'concrete'
            def = DB.Concrete.(char(cg)).(key);
        case 'zong'
            def = DB.Steel.(char(sz)).(key);
        case 'gu'
            def = DB.Steel.(char(sg)).(key);
        case 'global'
            def = DB.Global.(key);
        otherwise
            error('unknown source')
    end
end

function x = invMapOne(u, def)
% 单点逆变换抽样
    switch def.dist
        case 'lognormal'
            p = def.para;
            x = logninv(u, p(1), p(2));
        case 'gamma'
            p = def.para;
            x = gaminv(u, p(1), p(2));
        case 'uniform'
            p = def.para;
            x = unifinv(u, p(1), p(2));
        case 'normal'
            [mu,sigma] = normalMuSigma(def);
            x = norminv(u, mu, sigma);
        otherwise
            error('unsupported dist')
    end
end

function [qL,qU] = distQuantile(def, pL, pU)
% 理论分位数上下限
    switch def.dist
        case 'lognormal'
            p = def.para;
            qL = logninv(pL, p(1), p(2));
            qU = logninv(pU, p(1), p(2));
        case 'gamma'
            p = def.para;
            qL = gaminv(pL, p(1), p(2));
            qU = gaminv(pU, p(1), p(2));
        case 'normal'
            [mu,sigma] = normalMuSigma(def);
            qL = norminv(pL, mu, sigma);
            qU = norminv(pU, mu, sigma);
        otherwise
            error('quantile not supported')
    end
end

function plotHistGlobal(AllTable, DB, vars, HistBins)
% 全体样本：与材料无关变量画图，uniform直方图严格边界
    n = numel(vars);
    nCol = 3; nRow = ceil(n/nCol);
    figure('Name','global vars','Color','w','Units','normalized','Position',[0.05 0.08 0.9 0.7]);

    for i = 1:n
        nm = vars{i};
        x = AllTable.(nm);
        def = DB.Global.(nm);

        subplot(nRow,nCol,i); hold on
        if strcmp(def.dist,'uniform')
            a = def.para(1); b = def.para(2);
            edges = linspace(a,b,HistBins+1);
            histogram(x,'BinEdges',edges,'Normalization','pdf','EdgeColor','k','FaceAlpha',0.6);
            xlim([a b]); % 严格边界
            xx = linspace(a,b,300);
            plot(xx, unifpdf(xx,a,b), 'r-','LineWidth',2);
        else
            histogram(x,HistBins,'Normalization','pdf','EdgeColor','k','FaceAlpha',0.6);
            xx = linspace(min(x), max(x), 300);
            plot(xx, pdfFromDef(xx, def), 'r-','LineWidth',2);
        end
        xlabel(nm,'FontName','Times New Roman'); ylabel('pdf','FontName','Times New Roman');
        set(gca,'FontName','Times New Roman','FontSize',16);
        % title(['hist + theory ',nm],'FontName','Times New Roman');
        grid on; box on; hold off
    end
end

function plotHistMaterialByCombo(AllTable, DB, combo, vars, HistBins)
% 指定组合：材料相关变量画图，红线用该组合对应参数
    mask = (AllTable.ConcreteGrade==combo.ConcreteGrade) & ...
           (AllTable.SteelGradeZong==combo.SteelGradeZong) & ...
           (AllTable.SteelGradeGu==combo.SteelGradeGu);

    nCombo = sum(mask);
    if nCombo < 10
        warning('该组合样本数太少：n=%d（建议提高Ntotal或改用配额方式）', nCombo);
    end

    n = numel(vars);
    nCol = 3; nRow = ceil(n/nCol);
    figure('Name','material vars by combo','Color','w','Units','normalized','Position',[0.05 0.05 0.9 0.85]);

    for i = 1:n
        nm = vars{i};
        x = AllTable.(nm);
        x = x(mask);

        subplot(nRow,nCol,i); hold on
        histogram(x,HistBins,'Normalization','pdf','EdgeColor','k','FaceAlpha',0.6);

        def = getDefForCombo(DB, nm, combo);
        xx = linspace(min(x)*0.95, max(x)*1.05, 300);
        plot(xx, pdfFromDef(xx, def), 'r-','LineWidth',2);  
        xlabel(nm,'FontName','Times New Roman'); ylabel('pdf','FontName','Times New Roman');
        set(gca,'FontName','Times New Roman','FontSize',16);
        % title(['hist + theory ',nm],'FontName','Times New Roman');
        grid on; box on; hold off
    end

    sgtitle(sprintf('%s + zong %s + gu %s   (n=%d)', ...
        combo.ConcreteGrade, combo.SteelGradeZong, combo.SteelGradeGu, nCombo), ...
        'FontName','Times New Roman','FontSize',20,'FontWeight','normal');
end

function def = getDefForCombo(DB, varName, combo)
% 返回该组合下该变量的分布定义
    switch varName
        case {'fc','Ec','epsc0'}
            def = DB.Concrete.(char(combo.ConcreteGrade)).(varName);
        case {'fyZong','EsZong'}
            key = replace(varName,'Zong','');  % fy / Es
            def = DB.Steel.(char(combo.SteelGradeZong)).(char(key));
        case {'fyGu'}
            def = DB.Steel.(char(combo.SteelGradeGu)).fy;
        otherwise
            error('unknown material var')
    end
end

function y = pdfFromDef(x, def)
% 理论pdf
    switch def.dist
        case 'lognormal'
            p = def.para; y = lognpdf(x, p(1), p(2));
        case 'gamma'
            p = def.para; y = gampdf(x, p(1), p(2));
        case 'uniform'
            p = def.para; y = unifpdf(x, p(1), p(2));
        case 'normal'
            [mu,sigma] = normalMuSigma(def);
            y = normpdf(x, mu, sigma);
        otherwise
            y = zeros(size(x));
    end
end

function plotMaterialGradeBars(AllTable, gradeVars)
% 作用：画离散材料等级（或任意离散变量）的频数柱状图
% 输入：
%   AllTable  : 抽样结果表
%   gradeVars : cell，例如 {'ConcreteGrade','SteelGradeZong','SteelGradeGu'}
%
% 用法：
%   plotMaterialGradeBars(AllTable, {'ConcreteGrade','SteelGradeZong','SteelGradeGu'});

    n = numel(gradeVars);
    nCol = 3;
    nRow = ceil(n/nCol);

    figure('Name','材料等级分布柱状图','Color','w','Units','normalized','Position',[0.10 0.12 0.75 0.55]);

    for i = 1:n
        v = gradeVars{i};

        subplot(nRow,nCol,i); hold on
        cats = categorical(AllTable.(v));       % 自动收集类别
        counts = countcats(cats);
        bar(counts);

        set(gca,'XTick',1:numel(categories(cats)),'XTickLabel',categories(cats))
        grid on; box on
        ylim([0 max(counts)*1.05]);
        xlabel(v,'FontName','Times New Roman','FontSize',16);
        ylabel('count','FontName','Times New Roman','FontSize',16);
        set(gca,'FontName','Times New Roman','FontSize',16)
        hold off
    end
end


function R = checkSampleVsTheory(x, def, varargin)
% 作用：检验样本 x 与理论分布 def 的一致性（K-S检验 + 分位数对比）
% 输入：
%   x   : 样本列向量
%   def : 分布定义结构体，字段：
%           def.dist  : 'normal'/'lognormal'/'gamma'/'uniform'
%           def.para  : 参数
%           def.ptype : normal参数类型 'mu_std'/'mu_cov'（可选）
% 输出：
%   R : 结构体，含 KS 结果与分位数对比表
%
% 可选参数（name-value）：
%   'Alpha'     : 显著性水平，默认0.05
%   'Quantiles' : 分位数数组，默认[0.05 0.25 0.5 0.75 0.95]
%   'DoPlotCDF' : 是否画CDF对比图，默认false
%
% 用法示例：
%   def_fc = DB.Concrete.C30.fc;
%   R = checkSampleVsTheory(AllTable.fc(mask), def_fc, 'DoPlotCDF', true);

    p = inputParser;
    p.addParameter('Alpha', 0.05, @(v)isnumeric(v)&&isscalar(v));
    p.addParameter('Quantiles', [0.05 0.25 0.5 0.75 0.95], @(v)isnumeric(v)&&isvector(v));
    p.addParameter('DoPlotCDF', false, @(v)islogical(v)&&isscalar(v));
    p.parse(varargin{:});

    alpha = p.Results.Alpha;
    qs = p.Results.Quantiles(:);
    doPlot = p.Results.DoPlotCDF;

    x = x(:);
    x = x(~isnan(x));

    % lognormal/gamma 仅对正值有意义
    dist = lower(def.dist);
    if any(strcmp(dist, {'lognormal','gamma'}))
        x = x(x > 0);
    end

    R = struct();
    R.N = numel(x);

    if R.N < 8
        warning('样本量偏小（N=%d），K-S检验与直方图判断都不稳定。', R.N);
    end

    % 理论 CDF/PDF/INV
    [cdfFun, invFun] = getCdfInv(def);

    % 经验与理论CDF
    xs = sort(x);
    F0 = cdfFun(xs);

    % K-S 检验：使用自定义CDF
    try
        [h, pval, ksstat] = kstest(xs, 'CDF', [xs, F0], 'Alpha', alpha);
    catch
        % 兼容旧版本：手算 KS 统计量并给近似p值
        n = numel(xs);
        Femp = (1:n)'/n;
        ksstat = max(abs(Femp - F0));
        pval = min(1, 2*exp(-2*n*ksstat^2)); % 近似
        h = (pval < alpha);
    end

    R.KS_h = h;
    R.KS_p = pval;
    R.KS_stat = ksstat;

    % 分位数对比
    qS = quantile(xs, qs);
    qT = invFun(qs);
    relErr = (qS - qT) ./ max(abs(qT), eps);

    R.QTable = table(qs, qS, qT, relErr, ...
        'VariableNames', {'p','SampleQ','TheoryQ','RelError'});

    % 可选画CDF对比图
    if doPlot
        figure('Color','w'); hold on; grid on; box on
        n = numel(xs);
        Femp = (1:n)'/n;
        plot(xs, Femp, 'k-', 'LineWidth', 1.6);
        plot(xs, F0,   'r--','LineWidth', 1.6);
        xlabel('x','FontName','Times New Roman');
        ylabel('CDF','FontName','Times New Roman');
        title(sprintf('CDF compare (%s): KS p=%.3g, stat=%.3g, N=%d', dist, pval, ksstat, n), ...
            'FontName','Times New Roman','FontWeight','normal');
        legend('Empirical CDF','Theory CDF','Location','best');
        hold off
    end
end

function [cdfFun, invFun] = getCdfInv(def)
% 根据 def 返回 cdf 与 inv 句柄（供K-S与分位数计算）
    dist = lower(def.dist);

    switch dist
        case 'lognormal'
            p = def.para;
            cdfFun = @(x) logncdf(x, p(1), p(2));
            invFun = @(q) logninv(q, p(1), p(2));

        case 'gamma'
            p = def.para;
            cdfFun = @(x) gamcdf(x, p(1), p(2));
            invFun = @(q) gaminv(q, p(1), p(2));

        case 'uniform'
            a = def.para(1); b = def.para(2);
            cdfFun = @(x) unifcdf(x, a, b);
            invFun = @(q) unifinv(q, a, b);

        case 'normal'
            [mu, sigma] = normalMuSigma(def);
            cdfFun = @(x) normcdf(x, mu, sigma);
            invFun = @(q) norminv(q, mu, sigma);

        otherwise
            error('不支持的分布类型：%s', dist);
    end
end

function [mu,sigma] = normalMuSigma(def)
% normal 的参数类型统一换算为 mu sigma
    p = def.para;
    switch lower(def.ptype)
        case 'mu_std'
            mu = p(1); sigma = p(2);
        case 'mu_cov'
            mu = p(1); sigma = p(1)*p(2);
        otherwise
            mu = p(1);
            if p(2) < 1, sigma = mu*p(2); else, sigma = p(2); end
    end
end