import React, { useState } from 'react';
import {
  Box,
  Drawer,
  AppBar,
  Toolbar,
  List,
  Typography,
  Divider,
  IconButton,
  ListItem,
  ListItemButton,
  ListItemIcon,
  ListItemText,
  Container,
  Avatar,
  Tooltip,
  Chip,
} from '@mui/material';
import {
  Menu as MenuIcon,
  Dashboard as DashboardIcon,
  Campaign as CampaignIcon,
  Settings as SettingsIcon,
  ChevronLeft as ChevronLeftIcon,
  Assessment as AssessmentIcon,
  Email as EmailIcon,
  Score as ScoreIcon,
  Schedule as ScheduleIcon,
  TrendingUp as TrendingUpIcon,
  Logout as LogoutIcon,
} from '@mui/icons-material';
import { useNavigate, useLocation } from 'react-router-dom';
import { useAuth } from '../../contexts/AuthContext';

const drawerWidth = 280;

interface LayoutProps {
  children: React.ReactNode;
}

const Layout: React.FC<LayoutProps> = ({ children }) => {
  const [open, setOpen] = useState(true);
  const navigate = useNavigate();
  const location = useLocation();
  const { logout } = useAuth();

  const toggleDrawer = () => {
    setOpen(!open);
  };

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const mainMenuItems = [
    { text: 'Dashboard', icon: <DashboardIcon />, path: '/dashboard', description: 'Overview & Analytics' },
    { text: 'Campaigns', icon: <CampaignIcon />, path: '/campaigns', description: 'Manage Campaigns' },
    { text: 'Lead Scoring', icon: <ScoreIcon />, path: '/lead-scores', description: 'Quality Ratings' },
    { text: 'Scheduled', icon: <ScheduleIcon />, path: '/scheduled', description: 'Auto-Run Queue' },
  ];

  const analyticsItems = [
    { text: 'Email Tracking', icon: <EmailIcon />, path: '/tracking', description: 'Opens & Clicks' },
    { text: 'Analytics', icon: <AssessmentIcon />, path: '/analytics', description: 'Performance Stats' },
    { text: 'Growth', icon: <TrendingUpIcon />, path: '/growth', description: 'Lead Growth' },
  ];

  const systemItems = [
    { text: 'Settings', icon: <SettingsIcon />, path: '/settings', description: 'Configuration' },
  ];

  const MenuItem = ({ item }: { item: any }) => (
    <ListItem disablePadding sx={{ mb: 0.5 }}>
      <Tooltip title={item.description} placement="right" arrow>
        <ListItemButton
          selected={location.pathname === item.path}
          onClick={() => navigate(item.path)}
          sx={{
            borderRadius: 2,
            mx: 1,
            '&.Mui-selected': {
              backgroundColor: 'primary.main',
              color: 'primary.contrastText',
              '&:hover': {
                backgroundColor: 'primary.dark',
              },
              '& .MuiListItemIcon-root': {
                color: 'primary.contrastText',
              },
            },
          }}
        >
          <ListItemIcon sx={{ minWidth: 40 }}>{item.icon}</ListItemIcon>
          <ListItemText 
            primary={item.text} 
            primaryTypographyProps={{ fontWeight: location.pathname === item.path ? 600 : 400 }}
          />
        </ListItemButton>
      </Tooltip>
    </ListItem>
  );

  return (
    <Box sx={{ display: 'flex' }}>
      <AppBar
        position="fixed"
        elevation={2}
        sx={{
          width: { sm: `calc(100% - ${open ? drawerWidth : 0}px)` },
          ml: { sm: `${open ? drawerWidth : 0}px` },
          transition: 'all 0.3s',
          backgroundColor: 'background.paper',
          color: 'text.primary',
        }}
      >
        <Toolbar>
          <IconButton
            color="inherit"
            aria-label="toggle drawer"
            onClick={toggleDrawer}
            edge="start"
            sx={{ mr: 2 }}
          >
            {open ? <ChevronLeftIcon /> : <MenuIcon />}
          </IconButton>
          
          <Box sx={{ flexGrow: 1 }} />
          
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
            <Chip 
              label="Pro" 
              color="primary" 
              size="small"
              sx={{ fontWeight: 600 }}
            />
            <Tooltip title="Logout">
              <IconButton onClick={handleLogout} color="inherit">
                <LogoutIcon />
              </IconButton>
            </Tooltip>
          </Box>
        </Toolbar>
      </AppBar>
      
      <Drawer
        variant="persistent"
        anchor="left"
        open={open}
        sx={{
          width: drawerWidth,
          flexShrink: 0,
          '& .MuiDrawer-paper': {
            width: drawerWidth,
            boxSizing: 'border-box',
            backgroundColor: '#f8f9fa',
            borderRight: '1px solid rgba(0,0,0,0.08)',
          },
        }}
      >
        {/* Logo Header */}
        <Box sx={{ p: 3, display: 'flex', alignItems: 'center', gap: 2 }}>
          <Avatar 
            sx={{ 
              width: 48, 
              height: 48, 
              background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
            }}
          >
            <CampaignIcon sx={{ color: 'white', fontSize: 28 }} />
          </Avatar>
          <Box>
            <Typography variant="h6" fontWeight="bold" sx={{ lineHeight: 1.2 }}>
              StructCrew
            </Typography>
            <Typography variant="caption" color="text.secondary" fontWeight={500}>
              LeadGen Pro
            </Typography>
          </Box>
        </Box>

        <Divider sx={{ mx: 2 }} />
        
        {/* Main Menu */}
        <Box sx={{ px: 1, py: 2 }}>
          <Typography 
            variant="overline" 
            sx={{ px: 2, color: 'text.secondary', fontWeight: 600, fontSize: '0.75rem' }}
          >
            Main Menu
          </Typography>
          <List dense>
            {mainMenuItems.map((item) => (
              <MenuItem key={item.text} item={item} />
            ))}
          </List>
        </Box>

        <Divider sx={{ mx: 2 }} />

        {/* Analytics */}
        <Box sx={{ px: 1, py: 2 }}>
          <Typography 
            variant="overline" 
            sx={{ px: 2, color: 'text.secondary', fontWeight: 600, fontSize: '0.75rem' }}
          >
            Analytics
          </Typography>
          <List dense>
            {analyticsItems.map((item) => (
              <MenuItem key={item.text} item={item} />
            ))}
          </List>
        </Box>

        <Divider sx={{ mx: 2 }} />

        {/* System */}
        <Box sx={{ px: 1, py: 2 }}>
          <Typography 
            variant="overline" 
            sx={{ px: 2, color: 'text.secondary', fontWeight: 600, fontSize: '0.75rem' }}
          >
            System
          </Typography>
          <List dense>
            {systemItems.map((item) => (
              <MenuItem key={item.text} item={item} />
            ))}
          </List>
        </Box>

        <Box sx={{ flexGrow: 1 }} />

        {/* Footer Info */}
        <Box sx={{ p: 2, textAlign: 'center' }}>
          <Typography variant="caption" color="text.secondary" display="block">
            v2.0.0 Pro
          </Typography>
          <Typography variant="caption" color="text.secondary" display="block" sx={{ mt: 0.5 }}>
            © 2025 StructCrew
          </Typography>
        </Box>
      </Drawer>
      
      <Box
        component="main"
        sx={{
          flexGrow: 1,
          bgcolor: 'background.default',
          minHeight: '100vh',
          p: 3,
          width: { sm: `calc(100% - ${open ? drawerWidth : 0}px)` },
          transition: 'all 0.3s',
        }}
      >
        <Toolbar />
        <Container maxWidth="xl">
          {children}
        </Container>
      </Box>
    </Box>
  );
};

export default Layout;
