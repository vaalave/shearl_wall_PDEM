% 计算LSidx所在滞回环的DI值
function DI_LS = DICalculate(foldwallname,WallName,LSidx)
%% 读取文件
% foldwallname = 'F:\Test - 足尺RC剪力墙\8-概率性评估\1-DataSet\A2\A2B1C1D2E3F3';
% WallName = 'A2B1C1D2E3F3';
cd(foldwallname)        %   运行目录位于A1B1C1D1E1F1文件夹
matfile = [WallName '.mat'];
load(matfile,'Data')
DI_LS = [];
%% DI指标参数设置
alpha_d = 0.85;
beta_d = 1 - alpha_d;
n_d = 4;
% DI指标   DI1为峰值损伤项   DI2为累积损伤项   每圈最大位移  循环加载last
[DI, DI1, DI2, disp_max] = deal([]);
%% 根据位移的正负识别滞回环
Displacement = Data(:,1);
Disp_location = [];
tol = 1e-10;  % 浮点误差容忍度
Displacement(abs(Displacement) < tol) = 0; %替换近0为0，便于符号判断
for i = 1 : length(Displacement)-1
    if Displacement(i)== 0
        % 连续为0的段落开始
        j = i;
        while j <= length(Displacement) && Displacement(j) == 0
            j = j + 1;
        end
        % 将这段连续0的最后一个索引加入
        Disp_location = [Disp_location, j - 1];
        i = j;  % 跳过这段连续0
    else
        i = i + 1;
    end
        if length(Disp_location) > 1
            if Disp_location(end) - Disp_location(end-1) < 2
                Disp_location(end) = [];             % 剔除过近的平衡点
            end
        end
end
location = Disp_location(2:2:end); %位移符号变化点

% figure(2)
% plot(Displacement, '-b');
% hold on;
% plot(location, Displacement(location), 'ro');
% plot(Disp_location,Displacement(Disp_location),'ro');
%% 计算LS0 1 2 3所在滞回环的DI
for i = 1:length(location)
% i = 1;
    data = [];
    if i==length(location)
        data = Data;
    else
        data = Data(1:location(i),1:2);
    end
    %% 计算Klinear
    m = location(6);  %线性段数据  第一圈滞回环 即m=84;
    [b,~,~,~,~] = regress(Data(1:m,2),[Data(1:m,1)]); %regress函数进行线性回归分析，b即为斜率
    Klinear = b;
    %% 滞回环位置索引
    if i==1
        start_point = 1;
    else
        start_point = location(i-1)+1;
    end
    end_point=location(i);
    %每圈滞回环位移绝对值最大值
    [~,index_max] = max(data(start_point:end_point,1));
    index_max=index_max+start_point-1;
    disp_max=[disp_max;Data(index_max,1)];
    % 滞回环的所在位置
    R2_D = [start_point end_point];
    %% 计算Keff等效刚度
    Keff = data(index_max,2)/data(index_max,1); % Keff为峰值位移所在点的力/峰值位移
    if   Keff/Klinear >= 1
         Keff = Klinear;
    end
    %% 响应追踪误差
    x = data(:,1);
    xr = data(:,2)/Klinear;
    x_error = xr - x;
    RMS_x = rms(x);     %计算x的均方根  x_rms
%     RMS_xr = rms(xr);   %参考模型xr的均方根
    RMS_x_error = rms(x_error); %计算残差的均方根 r_rms
    [~,~,~,~,stats] = regress(data(R2_D(1):R2_D(2),2),data(R2_D(1):R2_D(2),1));  %对峰值环进行线性回归分析
    R2 = stats(1);  %stats：包含有关回归模型的统计信息，例如 R 平方、F 统计量等
    %% 计算DI指标
    K_degradation = Keff/Klinear;
    DI_coef = [alpha_d,beta_d,n_d]; %计算参数
    % 计算峰值损伤项
    DI1_hy = 1-K_degradation;
    DI1_hy0=(DI1_hy).^(R2);     %峰值损伤项带R2
    DI1(end+1,1)=DI1_hy0;          %DI1为峰值损伤项
    % 计算累积损伤项
    DI2_hy = RMS_x_error/RMS_x;
    DI2_hy0 =(DI2_hy).^(R2);   %累积损伤项带R2
    DI2(end+1,1)=DI2_hy0;          %DI2为累积损伤项
    % 计算DI综合指标
    DI_hy = (DI_coef(1)*DI1_hy0+DI_coef(2)*DI2_hy0).^DI_coef(3);
    %%%% 找到每个LS所在滞回环对应的DI值
    inRange = (LSidx >= R2_D(1)) & (LSidx <= R2_D(2));
    indexInLS = find(inRange);
    DI_LS(indexInLS) = DI_hy;
end

end