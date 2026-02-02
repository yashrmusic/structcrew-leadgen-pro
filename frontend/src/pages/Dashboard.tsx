import React, { useEffect, useState } from 'react';
import {
  Grid,
  Paper,
  Typography,
  Box,
  Card,
  CardContent,
  LinearProgress,
  List,
  ListItem,
  ListItemText,
  Chip,
} from '@mui/material';
import {
  Campaign as CampaignIcon,
  Email as EmailIcon,
  CheckCircle as CheckCircleIcon,
  Error as ErrorIcon,
} from '@mui/icons-material';
import { PieChart } from '@mui/x-charts/PieChart';
import { dashboardApi } from '../services/api';
import { DashboardStats, Campaign } from '../types';

const Dashboard: React.FC = () => {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadStats();
  }, []);

  const loadStats = async () => {
    try {
      const response = await dashboardApi.getStats();
      setStats(response.data);
    } catch (error) {
      console.error('Failed to load stats:', error);
    } finally {
      setLoading(false);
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

  if (loading) {
    return <LinearProgress />;
  }

  if (!stats) {
    return <Typography>Error loading dashboard</Typography>;
  }

  const { overview, recent_campaigns, charts } = stats;

  return (
    <Box>
      <Box sx={{ mb: 4 }}>
        <Typography variant="h3" fontWeight="bold" gutterBottom>
          Dashboard
        </Typography>
        <Typography variant="body1" color="text.secondary">
          AI-Powered Instagram Lead Generation Platform • Transform architecture job posts into qualified leads
        </Typography>
      </Box>

      {/* Stats Cards */}
      <Grid container spacing={3} sx={{ mb: 4 }}>
        <Grid size={{ xs: 12, sm: 6, md: 3 }}>
          <Card>
            <CardContent>
              <Box sx={{ display: 'flex', alignItems: 'center' }}>
                <CampaignIcon color="primary" sx={{ mr: 2 }} />
                <Box>
                  <Typography variant="h6">{overview.total_campaigns}</Typography>
                  <Typography variant="body2" color="text.secondary">
                    Total Campaigns
                  </Typography>
                </Box>
              </Box>
            </CardContent>
          </Card>
        </Grid>

        <Grid size={{ xs: 12, sm: 6, md: 3 }}>
          <Card>
            <CardContent>
              <Box sx={{ display: 'flex', alignItems: 'center' }}>
                <EmailIcon color="primary" sx={{ mr: 2 }} />
                <Box>
                  <Typography variant="h6">{overview.total_emails}</Typography>
                  <Typography variant="body2" color="text.secondary">
                    Total Emails
                  </Typography>
                </Box>
              </Box>
            </CardContent>
          </Card>
        </Grid>

        <Grid size={{ xs: 12, sm: 6, md: 3 }}>
          <Card>
            <CardContent>
              <Box sx={{ display: 'flex', alignItems: 'center' }}>
                <CheckCircleIcon color="success" sx={{ mr: 2 }} />
                <Box>
                  <Typography variant="h6">{overview.sent_emails}</Typography>
                  <Typography variant="body2" color="text.secondary">
                    Emails Sent
                  </Typography>
                </Box>
              </Box>
            </CardContent>
          </Card>
        </Grid>

        <Grid size={{ xs: 12, sm: 6, md: 3 }}>
          <Card>
            <CardContent>
              <Box sx={{ display: 'flex', alignItems: 'center' }}>
                <ErrorIcon color="error" sx={{ mr: 2 }} />
                <Box>
                  <Typography variant="h6">{overview.failed_emails}</Typography>
                  <Typography variant="body2" color="text.secondary">
                    Failed
                  </Typography>
                </Box>
              </Box>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* Charts and Lists */}
      <Grid container spacing={3}>
        <Grid size={{ xs: 12, md: 6 }}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="h6" gutterBottom>
              Email Status Distribution
            </Typography>
            <PieChart
              series={[
                {
                  data: [
                    { id: 0, value: charts.emails_by_status.sent, label: 'Sent' },
                    { id: 1, value: charts.emails_by_status.pending, label: 'Pending' },
                    { id: 2, value: charts.emails_by_status.failed, label: 'Failed' },
                  ],
                },
              ]}
              width={400}
              height={200}
            />
          </Paper>
        </Grid>

        <Grid size={{ xs: 12, md: 6 }}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="h6" gutterBottom>
              Recent Campaigns
            </Typography>
            <List>
              {recent_campaigns.map((campaign: Campaign) => (
                <ListItem key={campaign.id} divider>
                  <ListItemText
                    primary={campaign.name}
                    secondary={`${campaign.posts_scraped} posts | ${campaign.emails_found} emails | ${campaign.emails_sent} sent`}
                  />
                  <Chip
                    label={campaign.status}
                    color={getStatusColor(campaign.status) as any}
                    size="small"
                  />
                </ListItem>
              ))}
            </List>
          </Paper>
        </Grid>
      </Grid>

      {/* Progress Overview */}
      <Paper sx={{ p: 3, mt: 3 }}>
        <Typography variant="h6" gutterBottom>
          Overall Progress
        </Typography>
        <Box sx={{ mb: 2 }}>
          <Typography variant="body2" gutterBottom>
            Email Send Rate: {overview.send_rate.toFixed(1)}%
          </Typography>
          <LinearProgress
            variant="determinate"
            value={overview.send_rate}
            sx={{ height: 10, borderRadius: 5 }}
          />
        </Box>
        <Grid container spacing={2}>
          <Grid size={{ xs: 4 }}>
            <Typography variant="body2" color="text.secondary">
              Posts Scraped: {overview.total_posts}
            </Typography>
          </Grid>
          <Grid size={{ xs: 4 }}>
            <Typography variant="body2" color="text.secondary">
              With OCR: {overview.posts_with_ocr}
            </Typography>
          </Grid>
          <Grid size={{ xs: 4 }}>
            <Typography variant="body2" color="text.secondary">
              Active Campaigns: {overview.active_campaigns}
            </Typography>
          </Grid>
        </Grid>
      </Paper>
    </Box>
  );
};

export default Dashboard;
