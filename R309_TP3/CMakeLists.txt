cmake_minimum_required(VERSION 3.16)
project(R309_TP3 C)
set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)
set(CMAKE_C_EXTENSIONS OFF)
set(CMAKE_RUNTIME_OUTPUT_DIRECTORY "${CMAKE_SOURCE_DIR}/build")
add_compile_definitions(_POSIX_C_SOURCE=200809L)
add_compile_options(-Wall -Wextra -Wpedantic)
add_library(protocole STATIC src/lignes.c src/protocole.c)
add_executable(server src/server_p1_p2.c)
target_link_libraries(server PRIVATE protocole m)
foreach(mode p1 p2)
    add_executable(client_${mode} src/client_${mode}.c src/client_commun.c)
    target_link_libraries(client_${mode} PRIVATE protocole m)
endforeach()
add_custom_target(indent
    COMMAND indent -bli0 -npsl -i3 -ts0 -sob src/client_p1.c -o src/client_p1_indent.c
    COMMAND indent -bli0 -npsl -i3 -ts0 -sob src/client_p2.c -o src/client_p2_indent.c
    COMMAND indent -bli0 -npsl -i3 -ts0 -sob src/server_p1_p2.c -o src/server_p1_p2_indent.c
    COMMAND indent -bli0 -npsl -i3 -ts0 -sob src/client_commun.c -o src/client_commun_indent.c
    COMMAND indent -bli0 -npsl -i3 -ts0 -sob src/lignes.c -o src/lignes_indent.c
    COMMAND indent -bli0 -npsl -i3 -ts0 -sob src/protocole.c -o src/protocole_indent.c
    WORKING_DIRECTORY "${CMAKE_SOURCE_DIR}"
    COMMENT "Indentation GNU indent (copies, non compilees)")
enable_testing()
find_package(Python3 REQUIRED COMPONENTS Interpreter)
add_executable(test_lecteur test_lecteur.c)
target_include_directories(test_lecteur PRIVATE src)
target_link_libraries(test_lecteur PRIVATE protocole m)
add_test(NAME conformite COMMAND "${Python3_EXECUTABLE}" "${CMAKE_SOURCE_DIR}/tests_tp3.py" "${CMAKE_SOURCE_DIR}/build")
set_tests_properties(conformite PROPERTIES TIMEOUT 90)
