% 从txt文件中提取mat文件
function extractDataMatFile(foldwallname,WallName)
    cd(foldwallname)        %   运行目录位于A1B1C1D1E1F1文件夹

    % 剪力-位移数据
    dispFile = 'Dis_Top.txt';
    forceFile = 'Force_Base.txt';
    dispData = load(dispFile);
    forceData = load(forceFile);
    Data(:,1) = dispData(:, 2);
    Data(:,2) = forceData(:, 1)/1000;

    % 应力-应变数据
    stressstrainZong = load("stressstrain211.txt");
    stressstrainUCC = load("stressstrain111.txt");
    stressstrainCC = load("stressstrain311.txt");

    stressZong = stressstrainZong(:,2);     % 纵筋应力
    strainCC = stressstrainCC(:,3);         % 底部控制截面约束区混凝土应变
    strainUCC = stressstrainUCC(:,3);       % 底部控制截面边缘混凝土应变

    save([WallName '.mat'],'Data','strainUCC','strainCC','stressZong');
    % 加载钢筋屈服应力，约束区混凝土极限应变
    modelPara = readcell('ModelParameters.csv');
    fy_long = modelPara{strcmp(string(modelPara(:,1)), 'fy_long'), 2};
    epsCCU  = modelPara{strcmp(string(modelPara(:,1)), 'eps1CU'),  2};
    save([WallName '.mat'],'fy_long','epsCCU','-append');
end



