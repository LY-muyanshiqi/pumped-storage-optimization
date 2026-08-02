@echo off
cd /d "C:\Users\mu'yan'shi'qi\Desktop\大学生零碳科技创新大赛\资料\全年抽蓄减碳效益优化计算"
echo ========================================
echo  Starting NSLDE Multi-Province Optimization
echo  Date: %date% %time%
echo ========================================
"C:\Program Files\MATLAB\R2024b\bin\matlab.exe" -batch "run_multi_province" -logfile run_multi_province.log
echo ========================================
echo  MATLAB finished with exit code: %ERRORLEVEL%
echo  Date: %date% %time%
echo ========================================
echo Running post-processing...
python convert_matlab_output.py
echo Done!
