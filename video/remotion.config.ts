import {Config} from '@remotion/cli/config';

Config.setVideoImageFormat('jpeg');
Config.setJpegQuality(95);
Config.setCrf(20);
Config.setOverwriteOutput(true);
Config.setColorSpace('bt709');
Config.setPixelFormat('yuv420p');
