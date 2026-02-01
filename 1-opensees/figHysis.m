function figHysis(foldwallname,WallName)
%% 提取LS界限点函数
cd(foldwallname)
matfile = [WallName '.mat'];
load(matfile)
Sum_Disp = Data(:,1);
Sum_Force = Data(:,2);

Orange = [1.0, 0.5, 0.0];
Green = [0.0, 0.5, 0.0];
Red = [0.5, 0.0, 0.0];
% 界限点与滞回曲线关系
figure;
h1 = plot(Sum_Disp,Sum_Force,'b-','LineWidth',1);hold on;grid on;
h0 = plot(Sum_Disp(LS0idx),Sum_Force(LS0idx),'d','MarkerFaceColor', 'r','MarkerEdgeColor','r','MarkerSize', 8);
h2 = plot(Sum_Disp(LS1idx),Sum_Force(LS1idx),'o','MarkerFaceColor', Orange,'MarkerEdgeColor',Orange,'MarkerSize', 8);
h3 = plot(Sum_Disp(LS2idx),Sum_Force(LS2idx),'s','MarkerFaceColor', Green,'MarkerEdgeColor',Green,'MarkerSize', 8);
h4 = plot(Sum_Disp(LS3idx),Sum_Force(LS3idx),'^','MarkerFaceColor', Red,'MarkerEdgeColor',Red,'MarkerSize', 8);
end