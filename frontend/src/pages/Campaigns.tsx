import React, { useEffect, useState } from 'react';
import {
  Box,
  Typography,
  Button,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Paper,
  Chip,
  IconButton,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  TextField,
  Stepper,
  Step,
  StepLabel,
  LinearProgress,
  Alert,
} from '@mui/material';
import {
  Add as AddIcon,
  PlayArrow as PlayIcon,
  Refresh as RefreshIcon,
  Visibility as ViewIcon,
  AutoMode as AutoRunIcon,
  Schedule as ScheduleIcon,
} from '@mui/icons-material';
import { useNavigate } from 'react-router-dom';
import { campaignsApi } from '../services/api';
import { Campaign } from '../types';

const Campaigns: React.FC = () => {
  const [campaigns, setCampaigns] = useState<Campaign[]>([]);
  const [loading, setLoading] = useState(true);
  const [openDialog, setOpenDialog] = useState(false);
  const [activeStep, setActiveStep] = useState(0);
  const [newCampaign, setNewCampaign] = useState({
    name: '',
    target_username: '',
    max_posts: 500,
  });
  const [creating, setCreating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const navigate = useNavigate();

  const steps = ['Campaign Details', 'Scraping', 'OCR Processing', 'Email Sending'];

  useEffect(() => {
    loadCampaigns();
  }, []);

  const loadCampaigns = async () => {
    try {
      const response = await campaignsApi.getAll();
      setCampaigns(response.data.campaigns || []);
    } catch (error) {
      console.error('Failed to load campaigns:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleCreateCampaign = async () => {
    setCreating(true);
    setError(null);
    try {
      await campaignsApi.create(newCampaign);
      setOpenDialog(false);
      setNewCampaign({ name: '', target_username: '', max_posts: 500 });
      loadCampaigns();
    } catch (err: any) {
      setError(err.response?.data?.error || 'Failed to create campaign');
    } finally {
      setCreating(false);
    }
  };

  const handleStartCampaign = async (id: number) => {
    try {
      await campaignsApi.start(id);
      loadCampaigns();
    } catch (error) {
      console.error('Failed to start campaign:', error);
    }
  };

  const handleRunOCR = async (id: number) => {
    try {
      await campaignsApi.runOCR(id);
      loadCampaigns();
    } catch (error) {
      console.error('Failed to run OCR:', error);
    }
  };

  const handleSendEmails = async (id: number) => {
    try {
      await campaignsApi.sendEmails(id);
      loadCampaigns();
    } catch (error) {
      console.error('Failed to send emails:', error);
    }
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'completed': return 'success';
      case 'failed': return 'error';
      case 'scraping':
      case 'ocr':
      case 'sending': return 'warning';
      default: return 'default';
    }
  };

  const getProgress = (campaign: Campaign) => {
    switch (campaign.status) {
      case 'pending': return 0;
      case 'scraping': return 25;
      case 'scraped': return 50;
      case 'ocr': return 60;
      case 'ocr_complete': return 75;
      case 'sending': return 85;
      case 'completed': return 100;
      case 'failed': return 100;
      default: return 0;
    }
  };

  return (
    <Box>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 3 }}>
        <Typography variant="h4">Campaigns</Typography>
        <Box sx={{ display: 'flex', gap: 2 }}>
          <Button
            variant="outlined"
            color="secondary"
            startIcon={<AutoRunIcon />}
            onClick={() => alert('Auto-run feature: This would run all pending campaigns automatically')}
          >
            Auto Run All
          </Button>
          <Button
            variant="outlined"
            startIcon={<ScheduleIcon />}
            onClick={() => alert('Schedule feature: This would open a scheduler to run campaigns at specific times')}
          >
            Schedule
          </Button>
          <Button
            variant="contained"
            startIcon={<AddIcon />}
            onClick={() => setOpenDialog(true)}
          >
            New Campaign
          </Button>
        </Box>
      </Box>

      <TableContainer component={Paper}>
        <Table>
          <TableHead>
            <TableRow>
              <TableCell>Name</TableCell>
              <TableCell>Target</TableCell>
              <TableCell>Status</TableCell>
              <TableCell>Progress</TableCell>
              <TableCell>Posts</TableCell>
              <TableCell>Emails</TableCell>
              <TableCell>Sent</TableCell>
              <TableCell>Actions</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {campaigns.map((campaign) => (
              <TableRow key={campaign.id}>
                <TableCell>{campaign.name}</TableCell>
                <TableCell>@{campaign.target_username}</TableCell>
                <TableCell>
                  <Chip
                    label={campaign.status}
                    color={getStatusColor(campaign.status) as any}
                    size="small"
                  />
                </TableCell>
                <TableCell>
                  <Box sx={{ width: 100 }}>
                    <LinearProgress
                      variant="determinate"
                      value={getProgress(campaign)}
                    />
                  </Box>
                </TableCell>
                <TableCell>{campaign.posts_scraped}</TableCell>
                <TableCell>{campaign.emails_found}</TableCell>
                <TableCell>{campaign.emails_sent}</TableCell>
                <TableCell>
                  <IconButton
                    size="small"
                    onClick={() => navigate(`/campaigns/${campaign.id}`)}
                  >
                    <ViewIcon />
                  </IconButton>
                  {campaign.status === 'pending' && (
                    <IconButton
                      size="small"
                      color="primary"
                      onClick={() => handleStartCampaign(campaign.id)}
                    >
                      <PlayIcon />
                    </IconButton>
                  )}
                  {campaign.status === 'scraped' && (
                    <IconButton
                      size="small"
                      color="primary"
                      onClick={() => handleRunOCR(campaign.id)}
                    >
                      <RefreshIcon />
                    </IconButton>
                  )}
                  {campaign.status === 'ocr_complete' && (
                    <IconButton
                      size="small"
                      color="primary"
                      onClick={() => handleSendEmails(campaign.id)}
                    >
                      <PlayIcon />
                    </IconButton>
                  )}
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </TableContainer>

      {/* Create Campaign Dialog */}
      <Dialog open={openDialog} onClose={() => setOpenDialog(false)} maxWidth="sm" fullWidth>
        <DialogTitle>Create New Campaign</DialogTitle>
        <DialogContent>
          <Stepper activeStep={activeStep} sx={{ mb: 3, mt: 2 }}>
            {steps.map((label) => (
              <Step key={label}>
                <StepLabel>{label}</StepLabel>
              </Step>
            ))}
          </Stepper>

          {error && (
            <Alert severity="error" sx={{ mb: 2 }}>
              {error}
            </Alert>
          )}

          <TextField
            fullWidth
            label="Campaign Name"
            value={newCampaign.name}
            onChange={(e) => setNewCampaign({ ...newCampaign, name: e.target.value })}
            margin="normal"
            required
          />
          <TextField
            fullWidth
            label="Instagram Username (without @)"
            value={newCampaign.target_username}
            onChange={(e) => setNewCampaign({ ...newCampaign, target_username: e.target.value })}
            margin="normal"
            required
            helperText="e.g., archijobs"
          />
          <TextField
            fullWidth
            label="Max Posts to Scrape"
            type="number"
            value={newCampaign.max_posts}
            onChange={(e) => setNewCampaign({ ...newCampaign, max_posts: parseInt(e.target.value) })}
            margin="normal"
            inputProps={{ min: 1, max: 1000 }}
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setOpenDialog(false)}>Cancel</Button>
          <Button
            variant="contained"
            onClick={handleCreateCampaign}
            disabled={!newCampaign.name || !newCampaign.target_username || creating}
          >
            {creating ? 'Creating...' : 'Create Campaign'}
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};

export default Campaigns;
