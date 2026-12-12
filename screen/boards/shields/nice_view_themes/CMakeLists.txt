if(CONFIG_ZMK_DISPLAY AND CONFIG_NICE_VIEW_WIDGET_STATUS)
  zephyr_library_include_directories(${CMAKE_SOURCE_DIR}/include)
  # generated/ holds the images and fonts of all widgets, and
  # generated/<theme>/ the layout of each theme in themes/.
  # CONFIG_NICE_VIEW_THEMES_THEME selects the theme.
  set(nice_view_themes_theme ${CMAKE_CURRENT_LIST_DIR}/generated/${CONFIG_NICE_VIEW_THEMES_THEME})
  if(NOT CONFIG_NICE_VIEW_THEMES_THEME OR NOT EXISTS ${nice_view_themes_theme}/layout.h)
    file(GLOB nice_view_themes_themes LIST_DIRECTORIES true RELATIVE ${CMAKE_CURRENT_LIST_DIR}/generated
      ${CMAKE_CURRENT_LIST_DIR}/generated/*)
    list(FILTER nice_view_themes_themes EXCLUDE REGEX "\\.")
    list(JOIN nice_view_themes_themes ", " nice_view_themes_themes)
    message(FATAL_ERROR "CONFIG_NICE_VIEW_THEMES_THEME=\"${CONFIG_NICE_VIEW_THEMES_THEME}\" is not a theme. "
      "The themes are: ${nice_view_themes_themes}")
  endif()
  zephyr_library_include_directories(
    ${CMAKE_CURRENT_LIST_DIR}/src
    ${CMAKE_CURRENT_LIST_DIR}/generated
    ${nice_view_themes_theme}
  )
  # Both halves compile all widgets and all generated data. The layout of
  # each half (layout.c) uses only some of them, and the linker removes the
  # others.
  file(GLOB nice_view_themes_sources CONFIGURE_DEPENDS
    ${CMAKE_CURRENT_LIST_DIR}/src/*.c
    ${CMAKE_CURRENT_LIST_DIR}/widgets/*/*.c
    ${CMAKE_CURRENT_LIST_DIR}/generated/*.c
    ${nice_view_themes_theme}/*.c
  )
  zephyr_library_sources(custom_status_screen.c ${nice_view_themes_sources})
endif()
