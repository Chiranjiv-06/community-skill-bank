import React from 'react';
import MatchingPage from './MatchingPage';

/**
 * RecommendationsPage has been merged into MatchingPage ("Volunteer Matching & Recommendations").
 * This component remains as a backwards-compatible delegate opening the recommendations tab.
 */
export const RecommendationsPage = () => {
  return <MatchingPage initialTab="recommendations" />;
};

export default RecommendationsPage;
