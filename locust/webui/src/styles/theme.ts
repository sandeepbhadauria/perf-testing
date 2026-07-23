import { PaletteMode, createTheme as baseCreateTheme } from '@mui/material';

const createTheme = (mode: PaletteMode) =>
  baseCreateTheme({
    palette: {
      mode,
      primary: {
        main: '#1565c0',
      },
      success: {
        main: '#2196f3',
      },
    },
    components: {
      MuiCssBaseline: {
        styleOverrides: {
          ':root': {
            '--footer-height': '40px',
          },
          p: { margin: 0 },
          ul: { paddingLeft: '16px' },
        },
      },
    },
  });

export default createTheme;
