function LSidx = LSExtract(foldwallname,WallName)
%% 提取LS界限点函数
% 加载数据文件
cd(foldwallname)
matfile = [WallName '.mat'];
load(matfile,'strainUCC','stressZong','strainCC','epsCCU','fy_long')
%% LS0、1、2、3
% LS0:表面混凝土应变达到0.0005
LS0idx = find(strainUCC > 0.0005, 1, 'first');
% LS1：纵筋第一次达到屈服应力点
% 到达屈服点时，后续又有部分钢筋强度回落至非屈服状态，故乘以1.0075确保之后应力均大于屈服强度
LS1idx = find(abs(stressZong) > fy_long*1.0075, 1, 'first');
% LS2：约束区混凝土第一次达到压应变-0.0065
LS2idx = find(strainCC < -0.0065, 1, 'first');
% LS3：约束区混凝土达到极限压应变-epsCCU
LS3idx = find(strainCC < -epsCCU, 1, 'first');

% LS3idx为空则标记此剪力墙，未达到极限压应变
if isempty(LS3idx)
    LS3idx = NaN;
end

LSidx = [LS0idx LS1idx LS2idx LS3idx];
end