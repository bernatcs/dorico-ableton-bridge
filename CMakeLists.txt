cmake_minimum_required(VERSION 3.22)
project(dorico_ableton_bridge VERSION 0.1.0)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_OSX_DEPLOYMENT_TARGET "11.0" CACHE STRING "")

include(FetchContent)
FetchContent_Declare(JUCE
    GIT_REPOSITORY https://github.com/juce-framework/JUCE.git
    GIT_TAG 9.0.7
    GIT_SHALLOW TRUE)
FetchContent_MakeAvailable(JUCE)

juce_add_plugin(DoricoAbletonBridge
    COMPANY_NAME "dorico-ableton-bridge"
    BUNDLE_ID com.doricoabletonbridge.plugin
    PLUGIN_MANUFACTURER_CODE Dclk
    PLUGIN_CODE Dclk
    PRODUCT_NAME "Dorico-Ableton Bridge"
    FORMATS VST3
    IS_SYNTH TRUE
    NEEDS_MIDI_INPUT FALSE
    NEEDS_MIDI_OUTPUT FALSE
    VST3_CATEGORIES Instrument Tools
    COPY_PLUGIN_AFTER_BUILD TRUE)

target_sources(DoricoAbletonBridge PRIVATE src/Plugin.cpp)

target_compile_definitions(DoricoAbletonBridge PUBLIC
    JUCE_WEB_BROWSER=0
    JUCE_USE_CURL=0
    JUCE_VST3_CAN_REPLACE_VST2=0
    DORICO_ABLETON_BRIDGE_HELPER="${CMAKE_SOURCE_DIR}/helper/dorico_ableton_bridge_helper.py")

target_link_libraries(DoricoAbletonBridge
    PRIVATE juce::juce_audio_utils
    PUBLIC juce::juce_recommended_config_flags juce::juce_recommended_warning_flags)

juce_add_console_app(DoricoAbletonBridgeTests PRODUCT_NAME "DoricoAbletonBridgeTests")
target_sources(DoricoAbletonBridgeTests PRIVATE tests/tests.cpp)
target_compile_definitions(DoricoAbletonBridgeTests PRIVATE JUCE_USE_CURL=0 JUCE_WEB_BROWSER=0)
target_link_libraries(DoricoAbletonBridgeTests PRIVATE juce::juce_audio_basics juce::juce_recommended_config_flags)

juce_add_console_app(DoricoAbletonBridgeHostCheck PRODUCT_NAME "DoricoAbletonBridgeHostCheck")
target_sources(DoricoAbletonBridgeHostCheck PRIVATE tests/host_check.cpp)
target_compile_definitions(DoricoAbletonBridgeHostCheck PRIVATE JUCE_USE_CURL=0 JUCE_WEB_BROWSER=0 JUCE_PLUGINHOST_VST3=1)
target_link_libraries(DoricoAbletonBridgeHostCheck PRIVATE juce::juce_audio_processors juce::juce_recommended_config_flags)
