# 拾账 1.0.0

面向 Android 的本地记账应用，基于 [keeping-accounts-app](https://github.com/Shijinran2004-OSS/keeping-accounts-app) 定制。支持手工记账、账户与分类、账单导出和合并还原。授权后还可识别支付截图、付款通知或特定应用的付款结果页。三个入口共用去重规则，疑似重复的记录交由用户复核。

- 截图识别在手机本地运行。照片、通知和无障碍权限均可分别选择，手动记录无需这些权限。
- 识别可能漏记、误记或重复。请以实际账单为准。导出的账本未加密，避免上传至公开仓库。
- Android 包名为 `com.shizhang.pocket`，版本号为 100。使用独立签名构建时，先备份原有数据。

## 还原源码

本仓库提供源码差异、校验清单和离线应用脚本。基线为 [Shijinran2004-OSS/keeping-accounts-app 的指定提交](https://github.com/Shijinran2004-OSS/keeping-accounts-app/tree/6b47497c66b0875c54dec19998c9b456a2e98a15)，完整提交号为 `6b47497c66b0875c54dec19998c9b456a2e98a15`。只将补丁用于新下载的源码副本。

需要 Git 2.30 或更高版本、Python 3.10 或更高版本，以及下载上游源码的网络连接。脚本仅用 Python 标准库和 Git。以下命令适用于 Windows PowerShell。在 GitHub 选择 **Code → Download ZIP** 并解压本仓库，在包含 README.md 和 apply.py 的目录中打开终端。先运行下面一段，最后两条命令通过后再运行下一段。

~~~powershell
git init ../shizhang-src
git -C ../shizhang-src remote add origin https://github.com/Shijinran2004-OSS/keeping-accounts-app.git
git -C ../shizhang-src fetch --depth=1 origin 6b47497c66b0875c54dec19998c9b456a2e98a15
git -C ../shizhang-src -c core.autocrlf=false checkout --detach FETCH_HEAD
git -C ../shizhang-src rev-parse HEAD
python apply.py ../shizhang-src --check
~~~

也可下载[基线源码 ZIP](https://github.com/Shijinran2004-OSS/keeping-accounts-app/archive/6b47497c66b0875c54dec19998c9b456a2e98a15.zip)，解压后将含上游 LICENSE 的根目录命名为 `shizhang-src`，放在本仓库目录旁。无需初始化 Git 仓库，直接执行上方最后一条检查命令。

~~~powershell
python apply.py ../shizhang-src
Set-Location -LiteralPath ../shizhang-src
~~~

脚本先校验原始文件，再从指定基线按行号读取补丁需要的上下文，在临时目录试应用补丁并校验结果。使用 `--check` 时不写入上游目录。正式运行会修改 50 个文件并新增 21 个文件。文件内容和 SHA-256 记录在 `manifest.json` 中。`changes.patch.in` 需要脚本还原上下文，请使用上述命令。

若出现基线不匹配提示，保留原目录，在新目录下载指定提交后再试。脚本不会自动合并本地改动。验证范围包括受影响文件的内容、Windows 换行符和冲突检测。未进行整包编译或真机验收。

## 快速验证识别规则

准备 JDK 17 并将 javac、java 加入 PATH。在还原后的项目根目录执行以下命令。测试使用模拟数据，不需要手机和 Android SDK。本次验证通过 55 项付款判定测试、77 项通知判定测试和 100 项前端测试，已完成前端构建。

~~~powershell
$src = "android/app/src/main/java/com/shijinran/money/capture"
$test = New-Item -ItemType Directory -Path (Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString()))
javac -encoding UTF-8 -d $test.FullName "$src/PaymentJudge.java" "$src/NoticeJudge.java" tools/PaymentJudgeTest.java tools/NoticeJudgeTest.java
java -ea -cp $test.FullName PaymentJudgeTest
java -ea -cp $test.FullName NoticeJudgeTest
~~~

## 构建 Android 调试版

准备 Node.js 22 或 24、npm、JDK 17、Android SDK Platform 36 和 Build Tools 36.0.0。设置 JAVA_HOME 和 ANDROID_HOME。首次构建需要访问 npm、Gradle、Google Maven、Maven Central 和 GitHub。

~~~powershell
npm ci
npm run check
npm test
npm run build
npx cap sync android
Set-Location -LiteralPath android
.\gradlew.bat "-PocrAbi=arm64-v8a,armeabi-v7a,x86_64" :app:testDebugUnitTest :app:assembleDebug
~~~

调试包通常位于 `android/app/build/outputs/apk/debug/`。若 OCR 组件下载失败，可从 [RapidOcrAndroidOnnx 1.3.0](https://github.com/RapidAI/RapidOcrAndroidOnnx/releases/tag/1.3.0) 获取 OcrLibrary-1.3.0-release.aar。核对 SHA-256 值 `735efdaeb7e43591eeabbb52d34064dea68aa0fcfc4554d04a0bfe44334e6e18` 后放入 android/app/libs。

## 公开范围与许可

上游版权归 Printfhappy（2026）所有，代码按 [MIT](LICENSE) 提供，请保留原版权及许可声明。上游 README 和构建文件的版本标记有差异，请以指定提交为准。

补丁保留上游图标、字体、软件源和 Gradle 分发设置，不含个人账本、收付款截图、密钥、APK、图像原件、模型或字体二进制。测试仅含模拟交易。公开分发完整应用前，请另行核对 [字体说明](https://github.com/Shijinran2004-OSS/keeping-accounts-app/blob/6b47497c66b0875c54dec19998c9b456a2e98a15/src/assets/fonts/LICENSE.md) 中 HarmonyOS Sans SC 与 Nunito 的子集化、嵌入及再分发要求，以及 OCR、模型和 ONNX Runtime 的许可与声明。

